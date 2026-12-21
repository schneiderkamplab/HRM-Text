from typing import Literal, TYPE_CHECKING, Tuple, Dict, Any, Optional

import torch
from torch import nn
from torch import Tensor

from models.common import trunc_normal_init_
from models.transformer import Transformer, Cache, TransformerConfig

if TYPE_CHECKING:
    from models.stability_diagnostics import StabilityDiagnostics


class HierarchicalReasoningModelConfig(TransformerConfig):
    half_layers: bool = False
    recurrent_cross_attention: bool = False
    recurrent_concat_attention: bool = False

    cycle_variants: Literal["off", "full_budget"] = "off"
    cycle_variant_seed: Optional[int] = None
    cycle_sampler_version: Literal[1] = 1

    H_cycles: int
    L_cycles: int

    bp_warmup_ratio: float = 0.0
    bp_min_steps: int = 2
    bp_max_steps: int = 5
    fwd_bwd_dtype: str = "bfloat16"

    # Change some Transformer config of H-level
    # TODO: Try asymmetric H and L module, such as different size, hidden dims, architecture, attention type, etc.
    H_override: Dict[str, Any] = {}


class HierarchicalReasoningModelRecurrentBlock(nn.Module):
    def __init__(self, config: TransformerConfig) -> None:
        super().__init__()
        self.core = Transformer(config)

        # Create cache function
        self.create_cache = self.core.create_cache

    def forward(
        self,
        hidden_states: Tensor,
        input_injection: Tensor,
        stability_diagnostics: Optional["StabilityDiagnostics"] = None,
        stability_scope: Optional[str] = None,
        **kwargs,
    ) -> Tensor:
        # Input injection (add)
        # TODO: Try better alternatives, such as GRU / gating in the following papers
        # Alternatively, "fixed" gating that does not depend on hidden state is also worth trying
        # E.g. only depends on position and index of hidden_states dimension
        # https://arxiv.org/pdf/1910.06764
        # https://arxiv.org/pdf/2202.10447
        
        # TODO: Asymmetric fusion is also worth trying. assign different number of tokens to H and L.
        combined = hidden_states + input_injection
        if stability_diagnostics is not None:
            if stability_scope is None:
                raise ValueError("stability_scope is required when diagnostics are enabled")
            stability_diagnostics.record_tensor(
                f"recurrent/{stability_scope}/hidden", hidden_states, record_gradient=True
            )
            stability_diagnostics.record_tensor(
                f"recurrent/{stability_scope}/injection", input_injection, record_gradient=True
            )
            stability_diagnostics.record_tensor(
                f"recurrent/{stability_scope}/combined", combined, record_gradient=True
            )
            stability_diagnostics.record_pair(
                f"recurrent/{stability_scope}/hidden_injection", hidden_states, input_injection
            )
        output = self.core(
            combined,
            stability_diagnostics=stability_diagnostics,
            stability_scope=stability_scope,
            **kwargs,
        )
        if stability_diagnostics is not None:
            stability_diagnostics.record_tensor(
                f"recurrent/{stability_scope}/output", output, record_gradient=True
            )
        return output


class HierarchicalReasoningModel(nn.Module):
    def __init__(self, config_dict: dict) -> None:
        super().__init__()
        config = HierarchicalReasoningModelConfig(**config_dict)
        if config.recurrent_concat_attention and not config.recurrent_cross_attention:
            raise ValueError('Concatenated injection requires recurrent attention enabled')
        if config.half_layers:
            assert config.n_layers % 2 == 0, "n_layers must be divisible by 2."
            config.n_layers //= 2

        # Reasoning Layers
        # TODO: Asymmetric.
        block_type = HierarchicalReasoningModelRecurrentBlock
        if config.recurrent_cross_attention:
            from models.cross_state_injection import CrossStateRecurrentBlock
            block_type = CrossStateRecurrentBlock
        injection_options = {"concat": config.recurrent_concat_attention} if config.recurrent_cross_attention else {}
        self.H_level = block_type(TransformerConfig(**(config.model_dump() | config.H_override)), **injection_options)
        self.L_level = block_type(config, **injection_options)

        # Config
        self.H_cycles = config.H_cycles
        self.L_cycles = config.L_cycles
        self.bp_warmup_ratio = config.bp_warmup_ratio
        self.bp_min_steps = config.bp_min_steps
        self.bp_max_steps = config.bp_max_steps

        self.hidden_size = config.hidden_size
        self.head_hint = self.H_level.core.head_hint  # Hint for LMHead init (inherit from H)
        
        self.zL_init = nn.Buffer(trunc_normal_init_(torch.empty(config.hidden_size, dtype=getattr(torch, config.fwd_bwd_dtype)), std=1.0), persistent=True)
        
        # Create cache function
        self.create_cache = lambda **kwargs: dict(H=[self.H_level.create_cache(**kwargs) for _i in range(self.H_cycles)],
                                                  L=[self.L_level.create_cache(**kwargs) for _i in range(self.H_cycles * self.L_cycles)])

    def forward(
        self,
        carry: None,
        x: torch.Tensor,
        cache: Optional[dict[str, list[list[Cache]]]] = None,
        bp_steps: int = 2,
        H_cycles: Optional[int] = None,
        L_cycles: Optional[int] = None,
        stability_diagnostics: Optional["StabilityDiagnostics"] = None,
        **seq_info,
    ) -> Tuple[None, torch.Tensor]:
        if (H_cycles is None) != (L_cycles is None):
            raise ValueError("Both cycle overrides are required")
        if H_cycles is not None and cache is not None:
            raise ValueError("Cycle overrides cannot use inference caches")
        h_cycles = self.H_cycles if H_cycles is None else H_cycles
        l_cycles = self.L_cycles if L_cycles is None else L_cycles
        if h_cycles < 1 or l_cycles < 1:
            raise ValueError("Cycles must be positive")
        z_H, z_L = x, self.zL_init

        # Calculate H and L bp_steps
        # Priortize H, and at least 1 is allocated to L.
        H_bp_steps = min(h_cycles, bp_steps - 1)
        L_bp_steps = min(h_cycles * l_cycles, bp_steps - H_bp_steps)

        for i in range(h_cycles):
            for k in range(i * l_cycles, (i + 1) * l_cycles):
                with torch.set_grad_enabled(torch.is_grad_enabled() and (k >= h_cycles * l_cycles - L_bp_steps)):
                    z_L = self.L_level(
                        z_L,
                        z_H,
                        **seq_info,
                        cache=cache["L"][k] if cache is not None else None,
                        stability_diagnostics=stability_diagnostics,
                        stability_scope=f"L/cycle_{k:03d}" if stability_diagnostics is not None else None,
                    )
            
            with torch.set_grad_enabled(torch.is_grad_enabled() and (i >= h_cycles - H_bp_steps)):
                z_H = self.H_level(
                    z_H,
                    z_L,
                    **seq_info,
                    cache=cache["H"][i] if cache is not None else None,
                    stability_diagnostics=stability_diagnostics,
                    stability_scope=f"H/cycle_{i:03d}" if stability_diagnostics is not None else None,
                )

        return None, z_H

    def compute_train_extra_args(self, train_state: Any) -> dict[str, Any]:
        if self.bp_warmup_ratio == 0:
            return dict(bp_steps=self.bp_max_steps)
        return dict(bp_steps=self.bp_min_steps + int(min(1, train_state.step / (train_state.total_steps * self.bp_warmup_ratio)) * (self.bp_max_steps - self.bp_min_steps)))

    def initial_carry(self, batch_size: int, dtype: torch.dtype) -> None:
        return None
