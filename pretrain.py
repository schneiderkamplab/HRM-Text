from typing import Any, Literal, Optional
from dataclasses import dataclass
from pathlib import Path
from contextlib import nullcontext
import json
import math
import os
import re
import time
import yaml
import shutil

import torch
import torch.distributed as dist
import torch.distributed.checkpoint as dcp
from torch.distributed.checkpoint.state_dict import (
    StateDictOptions,
    get_model_state_dict,
    get_optimizer_state_dict,
    set_optimizer_state_dict,
    set_state_dict,
)
from torch.nn.parallel import DistributedDataParallel
from torch.distributed.fsdp import fully_shard, FSDPModule, MixedPrecisionPolicy
from torch.distributed.device_mesh import DeviceMesh, init_device_mesh
from torch import Tensor, nn
from torch.utils.data import DataLoader

import tqdm
import wandb
import coolname
import hydra
import pydantic
from omegaconf import DictConfig, OmegaConf

from models.layers import Carry
from models.activation_checkpointing import apply_activation_checkpointing
from models.common import IGNORE_LABEL_ID, prepare_prefixlm_batch, wrap_tensor
from models.gradient_clipping import clip_grad_norm_mean_units
from models.stability_diagnostics import StabilityDiagnostics, diagnostic_prefixlm_batch
from models.accelerator import (
    AcceleratorType,
    empty_accelerator_cache,
    memory_stats_for_device,
    set_accelerator_type,
    synchronize_device,
    torch_device_for_accelerator,
)
from models.transformer import Transformer, TransformerBlock
from models.adam_atan2 import AdamATan2
from models.module_learning_rates import configured_module_rates, module_lr_scales, module_lr_metrics, update_auto_module_rates, windowed_cosine_lr
from models.cycle_schedule import (arch_dict, validate_cycle_config, step_schemes,
                                   weighted_call_counts, cycle_contract, validate_cycle_resume)
from models.lr_rewarm import resolve_rewarm, rewarm_lr, rewarm_metadata
from models.lr_piecewise import piecewise_lr, validate_lr_points
from utils.functions import load_model_class, get_model_source_path
from utils.training_wandb import TrainingWandbLogger
from dataset_new import V1Dataset, V1DatasetConfig, V1DatasetMeta


class ArchConfig(pydantic.BaseModel):
    model_config = pydantic.ConfigDict(extra='allow')

    name: str
    head: str


class DataConfig(pydantic.BaseModel):
    model_config = pydantic.ConfigDict(extra='allow')

    path: str
    validation_path: Optional[str] = None
    target_only: bool = True  # Only supervise Answer.
    preserve_epoch_tail: bool = False
    homogeneous_categories: bool = False
    routing_categories: bool = False


class PretrainConfig(pydantic.BaseModel):
    # Config
    arch: ArchConfig
    data: DataConfig

    # Hyperparams
    global_batch_size: int
    epochs: int
    gradient_accumulation_steps: int = pydantic.Field(default=1, ge=1)
    prelude_packing_world_size: Optional[int] = pydantic.Field(default=None, ge=1)
    prelude_allow_topology_migration: bool = False
    gradient_clip_norm: Optional[float] = pydantic.Field(default=None, gt=0)
    gradient_skip_norm: Optional[float] = pydantic.Field(default=None, gt=0)
    gradient_skip_max_consecutive: int = pydantic.Field(default=3, ge=1)
    training_total_steps: Optional[int] = pydantic.Field(default=None, ge=1)

    lr: float
    lr_auto: bool = True
    lr_auto_scaling: Literal["inverse", "sqrt"] = "inverse"
    lr_piecewise_points: Optional[list[tuple[int, float]]] = None
    lr_rewarm_steps: int = pydantic.Field(default=0, ge=0)
    lr_rewarm_stages: int = pydantic.Field(default=1, ge=1)
    lr_rewarm_start_ratio: float = pydantic.Field(default=0.5, ge=0, le=1, allow_inf_nan=False)
    lr_rewarm_start_step: Optional[int] = pydantic.Field(default=None, ge=0)
    lr_decay_start_step: Optional[int] = pydantic.Field(default=None, ge=0)
    lr_decay_end_step: Optional[int] = pydantic.Field(default=None, ge=1)
    lr_embeddings: Optional[float] = pydantic.Field(default=None, ge=0, allow_inf_nan=False)
    lr_head: Optional[float] = pydantic.Field(default=None, ge=0, allow_inf_nan=False)
    lr_h: Optional[float] = pydantic.Field(default=None, ge=0, allow_inf_nan=False)
    lr_l: Optional[float] = pydantic.Field(default=None, ge=0, allow_inf_nan=False)
    lr_min_ratio: float
    lr_warmup_steps: int
    lr_cooldown_checkpoint: Optional[str] = None

    weight_decay: float
    beta1: float
    beta2: float
    optimizer: Literal['adam_atan2', 'muon', 'adamw'] = 'adam_atan2'
    adamw_eps: float = pydantic.Field(default=1e-8, gt=0)
    muon_momentum: float = pydantic.Field(default=0.95, ge=0, lt=1)
    muon_ns_steps: int = pydantic.Field(default=5, ge=1)
    muon_lr_scale: float = pydantic.Field(default=1.0, gt=0)
    ema: Optional[float] = None
    fwd_bwd_dtype: str = "bfloat16"
    activation_checkpointing: Literal["none", "full", "alternating", "every_sixth", "every_twelfth", "prelude_middle", "prelude_half_middle", "prelude_eight_middle", "l_only", "h_only"] = "none"
    accelerator_type: AcceleratorType = "sm100"
    distributed_strategy: Literal["fsdp", "ddp", "none"] = "fsdp"
    fsdp_params_precision: Literal["fp32", "bf16"] = "fp32"
    fsdp_wrap_policy: Literal["transformer_block", "recurrent_level", "single_unit"] = "transformer_block"
    fsdp_shard_degree: Optional[int] = pydantic.Field(default=None, ge=2)
    fsdp_reshard_after_forward: Optional[bool] = None
    fsdp_accumulation_sync_mode: Literal["no_sync", "reduce_scatter"] = "no_sync"
    ddp_params_precision: Literal["fp32", "bf16"] = "fp32"
    ddp_find_unused_parameters: bool = True
    compile_train_batch: bool = True
    compile_train_batch_mode: Literal[
        "default", "max-autotune-no-cudagraphs", "reduce-overhead"
    ] = "default"
    cycle_variants_prewarm: bool = True
    cycle_variants_allow_resume_change: bool = False
    memory_log_interval: int = 0
    empty_cache_interval: int = 0
    resume_trace: bool = False
    stability_diagnostics_interval: int = pydantic.Field(default=0, ge=0)
    stability_diagnostics_max_tokens_per_microbatch: int = pydantic.Field(default=4096, ge=1)
    stability_diagnostics_output: Optional[str] = None
    stability_diagnostics_wandb_detailed: bool = False
    experiment_metrics_output: Optional[str] = None
    experiment_update_probe_interval: int = pydantic.Field(default=0, ge=0)

    # Names
    project_name: Optional[str] = None
    run_name: Optional[str] = None
    wandb_run_id: Optional[str] = None
    wandb_resume: Optional[str] = None
    checkpoint_path: Optional[str] = None
    checkpoint_format: Literal["sharded", "unsharded"] = "sharded"
    resume_checkpoint_path: Optional[str] = None
    resume_checkpoint_tag: Optional[str] = None
    resume_epoch: Optional[int] = None
    resume_step: Optional[int] = None
    resume_batch_in_epoch: Optional[int] = None
    upcast_optimizer_state_on_resume: bool = False
    reset_ema_on_resume: bool = False

    # Extras
    seed: int = 0
    checkpoint_interval: int = 1
    checkpoint_step_interval: Optional[int] = None
    ephemeral_checkpoint_step_interval: Optional[int] = None
    max_steps: Optional[int] = None  # Optional early stop after this many optimizer steps (benchmarking/debugging).
    benchmark_state_fingerprint: bool = False
    stop_after_step: Optional[int] = None  # Gracefully stop after checkpointing this global optimizer step.
    suspend_after_steps: list[int] = pydantic.Field(default_factory=list)
    suspend_control_dir: Optional[str] = None
    suspend_poll_interval_steps: int = pydantic.Field(default=10, ge=1)
    suspend_wait_poll_seconds: float = pydantic.Field(default=2, gt=0)
    dataloader_prefetch_factor: int = pydantic.Field(default=8, ge=1)  # Batches prefetched by the (single) dataloader worker.
    dataloader_prefetch_threads: int = pydantic.Field(default=1, ge=1)
    log_interval: int = 5
    validation_interval: int = 0
    validation_batches: int = 0

    @pydantic.model_validator(mode='after')
    def check_intervals(self):
        validate_cycle_config(self)
        from training_suspend.protocol import steps
        self.suspend_after_steps = steps(self.suspend_after_steps)
        if self.suspend_after_steps and not self.suspend_control_dir:
            raise ValueError('suspend_after_steps requires suspend_control_dir')
        if self.suspend_control_dir and not self.checkpoint_path:
            raise ValueError('Suspension requires a recovery checkpoint_path')
        if self.lr_piecewise_points is not None:
            validate_lr_points(self.lr_piecewise_points)
            if (self.lr_rewarm_steps or self.lr_rewarm_start_step is not None
                or self.lr_decay_start_step is not None or self.lr_decay_end_step is not None
                or self.lr_cooldown_checkpoint is not None or self.lr_min_ratio != 1):
                raise ValueError('Piecewise LR cannot be combined with another LR schedule')
        if self.lr_cooldown_checkpoint is not None and (
            self.lr_rewarm_steps or self.lr_decay_start_step is not None
            or self.lr_decay_end_step is not None
        ):
            raise ValueError('Row-anchored cooldown cannot be combined with step decay or rewarm')
        if self.checkpoint_interval < 1:
            raise ValueError("checkpoint_interval must be >= 1")
        if self.checkpoint_step_interval is not None and self.checkpoint_step_interval < 1:
            raise ValueError("checkpoint_step_interval must be >= 1 when set")
        if self.ephemeral_checkpoint_step_interval is not None and self.ephemeral_checkpoint_step_interval < 1:
            raise ValueError("ephemeral_checkpoint_step_interval must be >= 1 when set")
        if self.stop_after_step is not None and self.stop_after_step < 1:
            raise ValueError("stop_after_step must be >= 1 when set")
        if self.log_interval < 1:
            raise ValueError("log_interval must be >= 1")
        if self.validation_interval < 0:
            raise ValueError("validation_interval must be >= 0")
        if self.validation_batches < 0:
            raise ValueError("validation_batches must be >= 0")
        return self


@dataclass
class TrainState:
    model: nn.Module
    carry: Optional[Carry]
    
    optim: AdamATan2

    step: int
    total_steps: int
    fwd_bwd_dtype: torch.dtype
    use_cuda_autocast: bool


@dataclass
class ResumeState:
    tag: str
    step: int
    start_epoch: int
    skip_batches: int
    start_row_cursor: Optional[int] = None
    resume_mode: str = "batch"


def trace_print(config: PretrainConfig, rank: int, message: str):
    if config.resume_trace:
        print(f"[resume_trace rank={rank}] {message}", flush=True)


# Env-gated torch.profiler hook (nsys unavailable on this host).
_PROF_START_STEP = int(os.environ.get("PROF_START_STEP", "0"))
_PROF_STOP_STEP = int(os.environ.get("PROF_STOP_STEP", "0"))
_PROF_TRACE_DIR = os.environ.get("PROF_TRACE_DIR", "")


def create_dataloader(
    config: PretrainConfig,
    local_batch_size: int,
    drop_last_batch: bool,
    rank: int,
    world_size: int,
    dataset_path: Optional[str] = None,
):
    dataset = V1Dataset(V1DatasetConfig(
        seed=config.seed,
        prefetch_threads=config.dataloader_prefetch_threads,

        dataset_path=dataset_path or config.data.path,
        drop_last_batch=drop_last_batch and not config.data.preserve_epoch_tail,
        preserve_epoch_tail=config.data.preserve_epoch_tail,

        target_only=config.data.target_only,
        mixed_lm=getattr(config.arch, "attn_type", "prefixlm") == "mixedlm",

        batch_max_length=local_batch_size,
        rank=rank,
        num_replicas=world_size,
        virtual_num_replicas=config.prelude_packing_world_size,
        homogeneous_categories=config.data.homogeneous_categories if dataset_path is None else False,
        routing_categories=config.data.routing_categories if dataset_path is None else False,
    ))
    num_workers = 0 if config.accelerator_type in ("mps", "cpu", "none") else 1
    dataloader_kwargs = {
        "dataset": dataset,
        "batch_size": None,
        "num_workers": num_workers,
        "pin_memory": config.accelerator_type in ("sm90", "sm100", "rocm"),
    }
    if num_workers > 0:
        # Count the worker's outstanding futures against the queue budget.
        queued = config.dataloader_prefetch_factor - (config.dataloader_prefetch_threads - 1)
        if queued < 1:
            raise ValueError("dataloader_prefetch_factor must cover dataloader_prefetch_threads")
        dataloader_kwargs |= {
            "prefetch_factor": queued,
            "persistent_workers": True,  # NOTE: Required for correct epoch handling
        }
    dataloader = DataLoader(**dataloader_kwargs)
    return dataloader, dataset.metadata


def apply_fsdp(
    module: nn.Module,
    param_dtype: torch.dtype,
    *,
    mesh: Optional[DeviceMesh] = None,
    reshard_after_forward: bool = False,
):
    fully_shard(module,
                mesh=mesh,
                mp_policy=MixedPrecisionPolicy(param_dtype=param_dtype,
                                               reduce_dtype=torch.get_default_dtype()),  # Use master dtype for reduction
                reshard_after_forward=reshard_after_forward)
    
    assert isinstance(module, FSDPModule)
    # Disable gradient division. Adams is scale invariant.
    # The FSDP2 API for this was renamed across torch versions; support both.
    if hasattr(module, "set_gradient_divide_factor"):
        module.set_gradient_divide_factor(1.0)
    else:
        module.set_reduce_scatter_divide_factor(1.0)
    if hasattr(module, "set_force_sum_reduction_for_comms"):
        module.set_force_sum_reduction_for_comms(True)


def create_fsdp_mesh(config: PretrainConfig) -> Optional[DeviceMesh]:
    """Create a native FSDP2 HSDP mesh, preserving the default 1D path."""
    degree = config.fsdp_shard_degree
    if degree is None:
        return None
    if not dist.is_available() or not dist.is_initialized():
        raise RuntimeError("fsdp_shard_degree requires initialized distributed training")

    world_size = dist.get_world_size()
    local_world_size = int(os.environ.get("LOCAL_WORLD_SIZE", torch.cuda.device_count()))
    if degree > local_world_size:
        raise ValueError(
            f"fsdp_shard_degree={degree} exceeds LOCAL_WORLD_SIZE={local_world_size}"
        )
    if world_size % degree != 0:
        raise ValueError(
            f"WORLD_SIZE={world_size} must be divisible by fsdp_shard_degree={degree}"
        )
    if degree == world_size:
        # mesh=None is the established full-world FSDP path.
        return None

    return init_device_mesh(
        "cuda",
        (world_size // degree, degree),
        mesh_dim_names=("replicate", "shard"),
    )


def fsdp_reshard_after_forward(config: PretrainConfig, *, checkpointed: bool) -> bool:
    if config.fsdp_reshard_after_forward is not None:
        return config.fsdp_reshard_after_forward
    # Preserve the existing activation-checkpointing integration by default.
    return checkpointed


def fsdp_wrap_modules(model: nn.Module, policy: str) -> list[nn.Module]:
    """Select bottom-up FSDP units while leaving the root wrapper unchanged."""
    if policy == "transformer_block":
        return [module for module in model.modules() if isinstance(module, TransformerBlock)]
    if policy == "recurrent_level":
        return [module for module in model.modules() if isinstance(module, Transformer)]
    if policy == "single_unit":
        # Whole model as one FSDP unit: only the root wrap remains, collapsing
        # per-block all-gathers/reduce-scatters into a single collective pair.
        return []
    raise ValueError(f"Unsupported fsdp_wrap_policy: {policy}")


def contains_checkpointed_block(
    module: nn.Module,
    checkpointed_blocks: set[nn.Module],
) -> bool:
    return any(child in checkpointed_blocks for child in module.modules())


def unwrap_model(model: nn.Module) -> nn.Module:
    if isinstance(model, DistributedDataParallel):
        return model.module
    return model


def compute_train_extra_args(model: nn.Module, train_state: TrainState) -> dict:
    return unwrap_model(model).compute_train_extra_args(train_state)  # pyright: ignore[reportCallIssue, reportAttributeAccessIssue]


def initial_model_carry(model: nn.Module, local_batch_size: int, dtype: torch.dtype) -> Optional[Carry]:
    module = unwrap_model(model)
    if hasattr(module, "initial_carry"):
        return module.initial_carry(local_batch_size, dtype=dtype)  # pyright: ignore[reportAttributeAccessIssue]
    if hasattr(module, "model") and hasattr(module.model, "initial_carry"):
        return module.model.initial_carry(local_batch_size, dtype=dtype)  # pyright: ignore[reportAttributeAccessIssue]
    raise AttributeError(f"{type(module).__name__} does not expose initial_carry")


def fsdp_model_dtype(config: PretrainConfig) -> torch.dtype:
    if config.fsdp_params_precision == "fp32":
        return torch.float32
    if config.fsdp_params_precision == "bf16":
        return torch.bfloat16
    raise ValueError(f"Unsupported fsdp_params_precision: {config.fsdp_params_precision}")


def ddp_model_dtype(config: PretrainConfig, fwd_bwd_dtype: torch.dtype) -> torch.dtype:
    if config.ddp_params_precision == "fp32":
        return torch.float32
    if config.ddp_params_precision == "bf16":
        return fwd_bwd_dtype
    raise ValueError(f"Unsupported ddp_params_precision: {config.ddp_params_precision}")


def optimizer_ema_dtype(config: PretrainConfig) -> Optional[torch.dtype]:
    if config.distributed_strategy == "ddp" and config.ddp_params_precision == "bf16":
        return torch.float32
    if config.distributed_strategy == "fsdp" and config.fsdp_params_precision == "bf16":
        return torch.float32
    return None


def create_model_and_carry(config: PretrainConfig, train_metadata: V1DatasetMeta, local_batch_size: int, device: torch.device):
    model_cfg = (
        config.arch.model_dump()
        | train_metadata.model_dump()
        | config.data.model_dump()
        | {
            "fwd_bwd_dtype": config.fwd_bwd_dtype,
            "activation_checkpointing": config.activation_checkpointing,
        }
    )
    if config.arch.name == 'prelude@PreludeModel' and config.resume_checkpoint_path:
        model_cfg['hf_import'] = False
    fwd_bwd_dtype = getattr(torch, config.fwd_bwd_dtype)
    is_v2 = config.arch.name == 'baselines.hrm_v2@HierarchicalReasoningModel'
    if (config.data.homogeneous_categories or config.data.routing_categories) and not is_v2:
        raise ValueError('Metadata-guided routing currently requires HRM v2')
    if is_v2 and config.fsdp_wrap_policy == 'recurrent_level' and (
        model_cfg.get('gates_enabled', False) or model_cfg.get('mos_num_experts', 1) > 1
        or model_cfg.get('h_memory_branches', 1) > 1 or model_cfg.get('l_memory_branches', 1) > 1
    ):
        raise ValueError('V2 direct level parameter access requires fsdp_wrap_policy=transformer_block')

    # Instantiate model with head
    model_cls = load_model_class(config.arch.name)
    head_cls = load_model_class(config.arch.head)

    with torch.device(device):
        model: nn.Module = model_cls(model_cfg)
        carry = model.initial_carry(local_batch_size, dtype=fwd_bwd_dtype)  # pyright: ignore[reportCallIssue]
        # Attach loss head
        model = head_cls(model, model_cfg)

    checkpointed_blocks: set[nn.Module] = set()
    if config.activation_checkpointing != "none":
        checkpointed_blocks = apply_activation_checkpointing(model, config.activation_checkpointing)
        if not checkpointed_blocks:
            raise ValueError(
                f"activation_checkpointing={config.activation_checkpointing} found no matching TransformerBlock modules"
            )

    if dist.is_available() and dist.is_initialized():
        if config.distributed_strategy == "fsdp":
            fsdp_mesh = create_fsdp_mesh(config)
            model_dtype = fsdp_model_dtype(config)
            if model_dtype != torch.float32:
                model = model.to(dtype=model_dtype)

            # Broadcast buffers
            for buffer in model.buffers():
                dist.broadcast(buffer, src=0)

            for module in fsdp_wrap_modules(model, config.fsdp_wrap_policy):
                apply_fsdp(
                    module,
                    fwd_bwd_dtype,
                    mesh=fsdp_mesh,
                    reshard_after_forward=fsdp_reshard_after_forward(
                        config,
                        checkpointed=contains_checkpointed_block(
                            module, checkpointed_blocks
                        ),
                    ),
                )

            apply_fsdp(
                model,
                fwd_bwd_dtype,
                mesh=fsdp_mesh,
                reshard_after_forward=fsdp_reshard_after_forward(
                    config,
                    checkpointed=bool(checkpointed_blocks),
                ),
            )
        elif config.distributed_strategy == "ddp":
            if device.type != "cuda":
                raise RuntimeError("distributed_strategy=ddp is currently only supported for CUDA torchrun jobs")
            model_dtype = ddp_model_dtype(config, fwd_bwd_dtype)
            if model_dtype != torch.float32:
                model = model.to(dtype=model_dtype)
            model = DistributedDataParallel(
                model,
                device_ids=[device.index],
                output_device=device.index,
                find_unused_parameters=config.ddp_find_unused_parameters,
            )
        elif config.distributed_strategy == "none":
            pass
        else:
            raise ValueError(f"Unsupported distributed_strategy: {config.distributed_strategy}")
    elif config.distributed_strategy not in ("fsdp", "none"):
        raise RuntimeError(f"distributed_strategy={config.distributed_strategy} requires torchrun/distributed training")

    # ----Create optimizer----
    optimizer_cls, optimizer_params, optimizer_options = AdamATan2, model.parameters(), {}
    if config.optimizer == 'muon':
        from models.muon import MuonAdamW
        optimizer_cls, optimizer_params = MuonAdamW, model.named_parameters()
        optimizer_options = dict(momentum=config.muon_momentum, ns_steps=config.muon_ns_steps,
                                 muon_lr_scale=config.muon_lr_scale)
    if config.optimizer == 'adamw':
        if config.ema is not None or config.lr_auto or any(
            value is not None for value in configured_module_rates(config).values()
        ):
            raise ValueError('Native AdamW requires no EMA or per-module/invocation LR scaling')
        if any(p.dtype != torch.float32 for p in model.parameters()):
            raise ValueError('Native AdamW requires FP32 master parameters and optimizer state')
        optim = torch.optim.AdamW(model.parameters(), lr=0.0,
                                 betas=(config.beta1, config.beta2), eps=config.adamw_eps,
                                 weight_decay=config.weight_decay)
        return model, carry, optim
    optim = optimizer_cls(optimizer_params, **optimizer_options,
                      lr=0.0,
                      betas=(config.beta1, config.beta2),
                      weight_decay=config.weight_decay,
                      ema=config.ema,
                      ema_dtype=optimizer_ema_dtype(config),
                      parameter_lr_scales=module_lr_scales(model, config.lr, configured_module_rates(config)))

    return model, carry, optim


def init_train(config: PretrainConfig, rank: int, world_size: int, device: Optional[torch.device] = None):
    if config.prelude_packing_world_size is not None:
        if (config.arch.name != 'prelude@PreludeModel'
                or config.prelude_packing_world_size != world_size * config.gradient_accumulation_steps):
            raise ValueError('Prelude virtual packs must equal world size times accumulation')
    set_accelerator_type(config.accelerator_type)
    if device is None:
        device = torch_device_for_accelerator(config.accelerator_type, local_rank=rank)
    physical_batch_divisor = world_size * config.gradient_accumulation_steps
    assert config.global_batch_size % physical_batch_divisor == 0, (
        f"Global batch size {config.global_batch_size} must be divisible by "
        f"world_size * gradient_accumulation_steps ({world_size} * {config.gradient_accumulation_steps})."
    )
    local_batch_size = config.global_batch_size // physical_batch_divisor

    # Dataset
    train_loader, train_metadata = create_dataloader(config, local_batch_size, drop_last_batch=True,  rank=rank, world_size=world_size)

    # Model
    model, carry, optim = create_model_and_carry(config, train_metadata, local_batch_size, device)
    fwd_bwd_dtype = getattr(torch, config.fwd_bwd_dtype)

    # Train state
    # Estimated optimizer steps. Each epoch is iterated separately and drops its
    # own incomplete final effective batch. A global override is needed when a
    # run resumes at a nonzero step on a different dataset.
    estimated_total_steps = config.epochs * int(train_metadata.total_length // config.global_batch_size)
    total_steps = config.training_total_steps or estimated_total_steps
    train_state = TrainState(
        model=model,
        carry=carry,
        optim=optim,
        
        step=0,
        total_steps=total_steps,
        fwd_bwd_dtype=fwd_bwd_dtype,
        use_cuda_autocast=(
            config.distributed_strategy == "ddp"
            and device.type == "cuda"
            and fwd_bwd_dtype != torch.float32
        ),
    )
    return train_state, train_loader, train_metadata


def update_lr(config: PretrainConfig, train_state: TrainState, cooldown_ratio: Optional[float] = None) -> float:
    # Linear warmup cosine schedule
    if getattr(config, 'lr_piecewise_points', None) is not None:
        lr = piecewise_lr(config.lr_piecewise_points, train_state.step)
    elif cooldown_ratio is not None:
        lr = config.lr * cooldown_ratio
    elif config.lr_rewarm_steps:
        lr = rewarm_lr(config, train_state.step)
    elif config.lr_decay_start_step is not None or config.lr_decay_end_step is not None:
        if train_state.step < config.lr_warmup_steps:
            # Linear warmup from the decay floor (lr_min_ratio * lr) up to the full lr.
            lr = config.lr * (config.lr_min_ratio + (1 - config.lr_min_ratio)
                              * train_state.step / config.lr_warmup_steps)
        else:
            lr = windowed_cosine_lr(config.lr, config.lr_min_ratio, train_state.step,
                                   config.lr_decay_start_step, config.lr_decay_end_step)
    elif train_state.step < config.lr_warmup_steps:
        lr = config.lr * min(1.0, train_state.step / config.lr_warmup_steps)
    else:
        progress = (train_state.step - config.lr_warmup_steps) / (train_state.total_steps - config.lr_warmup_steps)
        lr = config.lr * (config.lr_min_ratio + max(0.0, (1 - config.lr_min_ratio) * 0.5 * (1.0 + math.cos(math.pi * progress))))

    for param_group in train_state.optim.param_groups:
        param_group["lr"] = lr

    return lr


def normalize_checkpoint_tag(tag: str) -> str:
    if tag.startswith("fsdp2_"):
        tag = tag.removeprefix("fsdp2_")
    elif tag.startswith("unsharded_"):
        tag = tag.removeprefix("unsharded_")
        if tag.endswith(".pt"):
            tag = tag.removesuffix(".pt")
    elif tag.startswith("carry_"):
        tag = tag.removeprefix("carry_")
    if os.path.basename(tag) != tag:
        raise ValueError(f"Checkpoint tag must be a name, not a path: {tag}")
    if not (tag.startswith("epoch_") or tag.startswith("step_") or tag.startswith("ephemeral_step_")):
        raise ValueError(f"Checkpoint tag must start with 'epoch_', 'step_', or 'ephemeral_step_': {tag}")
    return tag


def load_checkpoint_metadata(checkpoint_path: str, tag: str) -> dict:
    metadata_path = os.path.join(checkpoint_path, f"checkpoint_state_{tag}.json")
    if not os.path.isfile(metadata_path):
        return {}
    with open(metadata_path, "rt") as f:
        return json.load(f)


def infer_checkpoint_world_size(checkpoint_path: str, tag: str, metadata: dict) -> Optional[int]:
    if metadata.get("world_size") is not None:
        return int(metadata["world_size"])
    carry_pattern = re.compile(rf"^carry_{re.escape(tag)}\.(\d+)\.pt$")
    carry_ranks = {
        int(match.group(1))
        for name in os.listdir(checkpoint_path)
        if (match := carry_pattern.fullmatch(name)) is not None
    }
    return max(carry_ranks) + 1 if carry_ranks else None


def checkpoint_carry_policy(checkpoint_path: str, tag: str, metadata: dict) -> Literal["none", "per_rank"]:
    explicit_policy = metadata.get("carry_policy")
    if explicit_policy is not None:
        if explicit_policy not in ("none", "per_rank"):
            raise ValueError(f"Unsupported carry_policy={explicit_policy!r} in checkpoint {tag}")
        return explicit_policy

    # Legacy no-carry checkpoints wrote one serialized None per rank.
    inferred_world_size = infer_checkpoint_world_size(checkpoint_path, tag, metadata)
    legacy_policy: Literal["none", "per_rank"] = "per_rank"
    if not dist.is_available() or not dist.is_initialized() or dist.get_rank() == 0:
        if inferred_world_size is not None:
            carry_paths = [
                os.path.join(checkpoint_path, f"carry_{tag}.{rank}.pt")
                for rank in range(inferred_world_size)
            ]
            if all(os.path.isfile(path) for path in carry_paths) and all(
                torch.load(path, map_location="cpu", weights_only=False) is None
                for path in carry_paths
            ):
                legacy_policy = "none"
    if dist.is_available() and dist.is_initialized():
        policies = [legacy_policy]
        dist.broadcast_object_list(policies, src=0)
        legacy_policy = policies[0]
    return legacy_policy


def resolve_resume_state(config: PretrainConfig, current_local_batch_size: int) -> Optional[ResumeState]:
    if config.resume_checkpoint_path is None and config.resume_checkpoint_tag is None:
        return None
    if config.resume_checkpoint_path is None or config.resume_checkpoint_tag is None:
        raise ValueError("Both resume_checkpoint_path and resume_checkpoint_tag must be set to resume training")

    tag = normalize_checkpoint_tag(config.resume_checkpoint_tag)
    metadata = load_checkpoint_metadata(config.resume_checkpoint_path, tag)

    step = metadata.get("step", config.resume_step)
    epoch = metadata.get("epoch", config.resume_epoch)
    batch_in_epoch = metadata.get("batch_in_epoch", config.resume_batch_in_epoch)
    row_cursor = metadata.get("global_row_cursor_in_epoch")
    checkpoint_local_batch_size = metadata.get("local_batch_size")
    checkpoint_world_size = infer_checkpoint_world_size(
        config.resume_checkpoint_path, tag, metadata
    )
    current_world_size = dist.get_world_size() if dist.is_available() and dist.is_initialized() else 1
    batch_in_epoch_exact = bool(metadata.get("batch_in_epoch_exact", True))

    if tag.startswith("epoch_"):
        tag_epoch = int(tag.removeprefix("epoch_"))
        epoch = tag_epoch if epoch is None else int(epoch)
        step = -1 if step is None else int(step)
        return ResumeState(tag=tag, step=step, start_epoch=tag_epoch + 1, skip_batches=0)

    step_match = re.fullmatch(r"(?:ephemeral_)?step_(\d+)", tag)
    if step_match is None:
        raise ValueError(f"Unsupported checkpoint tag: {tag}")
    step = int(step_match.group(1)) if step is None else int(step)
    if epoch is None or batch_in_epoch is None:
        raise ValueError(
            f"Step checkpoint {tag} needs checkpoint_state_{tag}.json or explicit "
            "resume_epoch and resume_batch_in_epoch overrides"
        )
    start_row_cursor = None
    resume_mode = "batch"
    if (
        row_cursor is not None
        and checkpoint_local_batch_size is not None
        and (
            int(checkpoint_local_batch_size) != current_local_batch_size
            or (
                checkpoint_world_size is not None
                and int(checkpoint_world_size) != current_world_size
            )
            or not batch_in_epoch_exact
        )
    ):
        start_row_cursor = int(row_cursor)
        resume_mode = "row_cursor"
    return ResumeState(
        tag=tag,
        step=step,
        start_epoch=int(epoch),
        skip_batches=int(batch_in_epoch),
        start_row_cursor=start_row_cursor,
        resume_mode=resume_mode,
    )


def load_train_checkpoint(config: PretrainConfig, train_state: TrainState, rank: int, local_batch_size: int) -> Optional[ResumeState]:
    resume_state = resolve_resume_state(config, local_batch_size)
    if resume_state is None:
        return None

    assert config.resume_checkpoint_path is not None
    metadata = load_checkpoint_metadata(config.resume_checkpoint_path, resume_state.tag)
    if config.arch.name == 'prelude@PreludeModel':
        from models.prelude import training_contract, validate_training_contract
        validate_training_contract(metadata.get('prelude_training_contract'),
                                   training_contract(config, train_state.total_steps),
                                   allow_topology_migration=config.prelude_allow_topology_migration)
        previous_contract = metadata.get('prelude_training_contract', {})
        current_contract = training_contract(config, train_state.total_steps)
        if previous_contract.get('world_size') != current_contract['world_size']:
            if (metadata.get('carry_policy') != 'none'
                    or resume_state.start_row_cursor is None
                    or metadata.get('global_row_cursor_in_epoch') is None):
                raise ValueError('Prelude topology migration requires stateless carry and an exact saved row cursor')
    previous_config = os.path.join(config.resume_checkpoint_path, 'all_config.yaml')
    previous = {}
    if os.path.isfile(previous_config):
        with open(previous_config) as handle:
            previous = yaml.safe_load(handle)
    old_cycles = metadata.get('cycle_sampling', cycle_contract(previous, previous.get('training_total_steps')))
    validate_cycle_resume(old_cycles, cycle_contract(config, train_state.total_steps),
                          config.cycle_variants_allow_resume_change)
    if old_cycles != cycle_contract(config, train_state.total_steps):
        train_state._cycle_resume_contract_change = dict(previous=old_cycles,
            current=cycle_contract(config, train_state.total_steps), source_tag=resume_state.tag)
        if rank == 0:
            print(f"Explicit cycle sampling continuation: {train_state._cycle_resume_contract_change}", flush=True)

    if metadata.get('optimizer', previous.get('optimizer', 'adam_atan2')) != getattr(config, 'optimizer', 'adam_atan2'):
        raise ValueError('Optimizer changes require an explicit offline state conversion')
    old_homogeneous = metadata.get('homogeneous_categories', previous.get('data', {}).get('homogeneous_categories', False))
    mode_changed = old_homogeneous != getattr(config.data, 'homogeneous_categories', False)
    layout_changed = old_homogeneous and (
        infer_checkpoint_world_size(config.resume_checkpoint_path, resume_state.tag, metadata)
        not in (None, dist.get_world_size() if dist.is_initialized() else 1)
        or metadata.get('local_batch_size', local_batch_size) != local_batch_size
        or metadata.get('seed', previous.get('seed', 0)) != config.seed)
    if not resume_state.tag.startswith('epoch_') and (mode_changed or layout_changed):
        raise ValueError('Homogeneous sampler changes require an epoch-boundary resume')
    carry_policy = checkpoint_carry_policy(
        config.resume_checkpoint_path, resume_state.tag, metadata
    )
    checkpoint_world_size = infer_checkpoint_world_size(
        config.resume_checkpoint_path, resume_state.tag, metadata
    )
    current_world_size = dist.get_world_size() if dist.is_available() and dist.is_initialized() else 1
    if (
        carry_policy == "per_rank"
        and checkpoint_world_size is not None
        and checkpoint_world_size != current_world_size
    ):
        raise ValueError(
            "Cannot resume stateful per-rank carry across a world-size change: "
            f"checkpoint={checkpoint_world_size}, current={current_world_size}. "
            "Sample-keyed carry redistribution is not implemented."
        )
    carry_path = os.path.join(config.resume_checkpoint_path, f"carry_{resume_state.tag}.{rank}.pt")
    if carry_policy == "per_rank" and not os.path.isfile(carry_path):
        raise ValueError(f"Carry file not found: {carry_path}")

    trace_print(config, rank, f"load_checkpoint_begin tag={resume_state.tag} format={config.checkpoint_format}")
    if config.checkpoint_format == "sharded":
        load_sharded_train_state(config, train_state, resume_state.tag)
    elif config.checkpoint_format == "unsharded":
        load_unsharded_train_state(config, train_state, resume_state.tag, rank)
    else:
        raise ValueError(f"Unsupported checkpoint_format: {config.checkpoint_format}")
    trace_print(config, rank, f"load_checkpoint_end tag={resume_state.tag}")

    if config.upcast_optimizer_state_on_resume:
        trace_print(config, rank, "upcast_optimizer_state_begin")
        upcast_optimizer_state(train_state.optim)
        trace_print(config, rank, "upcast_optimizer_state_end")
    if config.reset_ema_on_resume:
        trace_print(config, rank, "reset_ema_to_params_begin")
        reset_optimizer_ema_to_params(train_state.optim)
        trace_print(config, rank, "reset_ema_to_params_end")

    if carry_policy == "none":
        train_state.carry = None
        trace_print(config, rank, "load_carry_skipped policy=none")
    else:
        trace_print(config, rank, f"load_carry_begin path={carry_path}")
        train_state.carry = torch.load(carry_path, map_location="cuda")
        trace_print(config, rank, "load_carry_end")
    if resume_state.step >= 0:
        train_state.step = resume_state.step
    elif resume_state.tag.startswith("epoch_"):
        completed_epoch = int(resume_state.tag.removeprefix("epoch_"))
        train_state.step = int(completed_epoch * train_state.total_steps // config.epochs)
        resume_state.step = train_state.step
    else:
        raise ValueError(f"Cannot infer resume step for checkpoint tag {resume_state.tag}")
    return resume_state


@torch.no_grad()
def upcast_optimizer_state(optim: AdamATan2):
    for state in optim.state.values():
        for key, value in list(state.items()):
            if torch.is_tensor(value) and value.is_floating_point() and value.dtype != torch.float32:
                state[key] = value.to(torch.float32)


@torch.no_grad()
def reset_optimizer_ema_to_params(optim: AdamATan2):
    for group in optim.param_groups:
        if group.get("ema") is None:
            continue
        for param in group["params"]:
            state = optim.state[param]
            if "param_ema" in state:
                state["param_ema"] = param.detach().clone().to(torch.float32)


def sharded_checkpoint_id(checkpoint_path: str, tag: str) -> str:
    return os.path.join(checkpoint_path, f"fsdp2_{tag}")


def unsharded_checkpoint_path(checkpoint_path: str, tag: str) -> str:
    return os.path.join(checkpoint_path, f"unsharded_{tag}.pt")


def load_sharded_train_state(config: PretrainConfig, train_state: TrainState, tag: str):
    assert config.resume_checkpoint_path is not None
    checkpoint_id = sharded_checkpoint_id(config.resume_checkpoint_path, tag)
    if not os.path.isdir(checkpoint_id):
        raise ValueError(f"Checkpoint directory not found: {checkpoint_id}")

    source_config_path = os.path.join(config.resume_checkpoint_path, 'all_config.yaml')
    if os.path.isfile(source_config_path):
        with open(source_config_path) as handle:
            source_config = yaml.safe_load(handle)
        if source_config.get('optimizer', 'adam_atan2') != getattr(config, 'optimizer', 'adam_atan2'):
            raise ValueError('Optimizer changes require an explicit offline state conversion')
    if config.arch.model_dump().get('upcycle_from_dense', False):
        if config.arch.name != 'baselines.hrm_v2@HierarchicalReasoningModel':
            raise ValueError('upcycle_from_dense requires HRM v2')
        from models.v2_checkpoint import load_upcycled_checkpoint
        load_upcycled_checkpoint(train_state.model, train_state.optim, checkpoint_id)
        return

    if config.arch.model_dump().get("gate_initialize_from_v1", False):
        if config.arch.name != "baselines.hrm_v2@HierarchicalReasoningModel":
            raise ValueError("gate_initialize_from_v1 requires the HRM v2 architecture")
        with open(os.path.join(config.resume_checkpoint_path, "all_config.yaml")) as handle:
            source_arch = yaml.safe_load(handle)["arch"]
        if source_arch["name"] == "baselines.hrm_nocarry_bp_warmup@HierarchicalReasoningModel":
            for field in ("H_cycles", "L_cycles"):
                if source_arch[field] != config.arch.model_dump()[field]:
                    raise ValueError(f"v1 -> v2 migration must preserve {field}")
            from models.v2_checkpoint import load_v1_checkpoint
            if not load_v1_checkpoint(train_state.model, train_state.optim, checkpoint_id):
                raise ValueError("Source claims v1 but contains v2 gate state")
            return
        if source_arch["name"] != config.arch.name:
            raise ValueError("Only the original HRM baseline can initialize v2 gates")

    model_state = train_state.model.state_dict()
    if config.arch.name == "baselines.hrm_v2@HierarchicalReasoningModel":
        # DCP loads a requested subset; it must not silently discard opt-in v2
        # modules after a default change (notably early gate-pilot checkpoints).
        metadata = dcp.FileSystemReader(checkpoint_id).read_metadata()
        source_keys = {key.removeprefix("model.") for key in metadata.state_dict_metadata
                       if key.startswith("model.")}
        unexpected = source_keys - set(model_state)
        if unexpected:
            raise ValueError("Checkpoint contains disabled or mismatched v2 features; "
                             "enable the original gates/experts/residual branches explicitly. "
                             f"Unexpected model keys: {sorted(unexpected)}")
    optim_state = get_optimizer_state_dict(train_state.model, train_state.optim)  # pyright: ignore[reportPrivateImportUsage]
    dcp.load({"model": model_state, "optim": optim_state}, checkpoint_id=checkpoint_id)
    if config.distributed_strategy == "ddp":
        train_state.model.load_state_dict(model_state)
        set_optimizer_state_dict(train_state.model, train_state.optim, optim_state)
        return
    set_state_dict(
        train_state.model,
        train_state.optim,
        model_state_dict=model_state,
        optim_state_dict=optim_state,
    )


def load_unsharded_train_state(config: PretrainConfig, train_state: TrainState, tag: str, rank: int):
    if config.arch.model_dump().get("gate_initialize_from_v1", False):
        with open(os.path.join(config.resume_checkpoint_path, "all_config.yaml")) as handle:
            source_arch = yaml.safe_load(handle)["arch"]["name"]
        if source_arch != "baselines.hrm_v2@HierarchicalReasoningModel":
            raise ValueError("v1 -> v2 initialization currently requires a sharded DCP checkpoint")
    assert config.resume_checkpoint_path is not None
    checkpoint_path = unsharded_checkpoint_path(config.resume_checkpoint_path, tag)
    if not os.path.isfile(checkpoint_path):
        raise ValueError(f"Checkpoint file not found: {checkpoint_path}")

    if config.arch.model_dump().get('upcycle_from_dense', False):
        from models.v2_checkpoint import expand_unsharded_state
        distributed = dist.is_available() and dist.is_initialized()
        options = StateDictOptions(full_state_dict=True, cpu_offload=True)
        target = get_model_state_dict(train_state.model, options=options)
        optim = get_optimizer_state_dict(train_state.model, train_state.optim, options=options)
        if not distributed or rank == 0:
            checkpoint = torch.load(checkpoint_path, map_location='cpu', weights_only=False)
            target, optim = expand_unsharded_state(target, optim, checkpoint)
        set_state_dict(train_state.model, train_state.optim, model_state_dict=target, optim_state_dict=optim,
                       options=StateDictOptions(full_state_dict=True, broadcast_from_rank0=distributed))
        return

    if dist.is_available() and dist.is_initialized():
        trace_print(config, rank, f"unsharded_load_begin path={checkpoint_path}")
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False) if (config.distributed_strategy == "ddp" or rank == 0) else {}
        trace_print(config, rank, f"unsharded_load_end keys={list(checkpoint.keys()) if checkpoint else []}")
        options = StateDictOptions(
            full_state_dict=True,
            cpu_offload=True,
            broadcast_from_rank0=config.distributed_strategy != "ddp",
        )
        trace_print(config, rank, "set_state_dict_begin")
        set_state_dict(
            train_state.model,
            train_state.optim,
            model_state_dict=checkpoint.get("model", {}),
            optim_state_dict=checkpoint.get("optim", {}),
            options=options,
        )
        trace_print(config, rank, "set_state_dict_end")
    else:
        trace_print(config, rank, f"unsharded_load_begin path={checkpoint_path}")
        checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
        trace_print(config, rank, f"unsharded_load_end keys={list(checkpoint.keys())}")
        trace_print(config, rank, "model_load_state_dict_begin")
        train_state.model.load_state_dict(checkpoint["model"])
        trace_print(config, rank, "model_load_state_dict_end")
        trace_print(config, rank, "optim_load_state_dict_begin")
        train_state.optim.load_state_dict(checkpoint["optim"])
        trace_print(config, rank, "optim_load_state_dict_end")


def save_sharded_train_state(config: PretrainConfig, train_state: TrainState, tag: str):
    assert config.checkpoint_path is not None
    if dist.is_available() and dist.is_initialized():
        dcp.save({"model": train_state.model.state_dict(), "optim": get_optimizer_state_dict(train_state.model, train_state.optim)},  # pyright: ignore[reportPrivateImportUsage]
                 checkpoint_id=sharded_checkpoint_id(config.checkpoint_path, tag))
    else:
        torch.save({"model": train_state.model.state_dict(), "optim": train_state.optim.state_dict()}, os.path.join(config.checkpoint_path, f"{tag}.pt"))


def save_unsharded_train_state(config: PretrainConfig, train_state: TrainState, tag: str, rank: int):
    assert config.checkpoint_path is not None
    if dist.is_available() and dist.is_initialized():
        options = StateDictOptions(full_state_dict=True, cpu_offload=True)
        model_state = get_model_state_dict(train_state.model, options=options)
        optim_state = get_optimizer_state_dict(train_state.model, train_state.optim, options=options)  # pyright: ignore[reportPrivateImportUsage]
        if rank == 0:
            torch.save(
                {"model": model_state, "optim": optim_state},
                unsharded_checkpoint_path(config.checkpoint_path, tag),
            )
    else:
        torch.save(
            {"model": train_state.model.state_dict(), "optim": train_state.optim.state_dict()},
            unsharded_checkpoint_path(config.checkpoint_path, tag),
        )


def forward_backward_batch_uncompiled(train_state: TrainState, batch: dict[str, Tensor], loss_scale: Tensor, **kwargs):
    device_type = batch["inputs"].device.type
    use_autocast = (
        (device_type in ("mps", "cpu") and train_state.fwd_bwd_dtype != torch.float32)
        or (device_type == "cuda" and train_state.use_cuda_autocast)
    )
    with torch.autocast(device_type=device_type, dtype=train_state.fwd_bwd_dtype, enabled=use_autocast, cache_enabled=False):
        train_state.carry, loss, metrics = train_state.model(batch=batch, carry=train_state.carry, **kwargs)
    (loss * loss_scale).backward()
    return metrics


forward_backward_batch = torch.compile(forward_backward_batch_uncompiled, dynamic=False)
if os.environ.get("TORCH_DYNAMO_CACHE_SIZE"):
    torch._dynamo.config.cache_size_limit = int(os.environ["TORCH_DYNAMO_CACHE_SIZE"])
    torch._dynamo.config.accumulated_recompile_limit = max(
        int(os.environ["TORCH_DYNAMO_CACHE_SIZE"]), torch._dynamo.config.accumulated_recompile_limit
    )
_COMPILED_FORWARD_BACKWARD = {
    "default": forward_backward_batch,
    "max-autotune-no-cudagraphs": torch.compile(
        forward_backward_batch_uncompiled,
        dynamic=False,
        mode="max-autotune-no-cudagraphs",
    ),
}


compiled_forward_backward_batch_cache: dict[str, Any] = {}

def compiled_forward_backward_batch(mode: str):
    try:
        return _COMPILED_FORWARD_BACKWARD[mode]
    except KeyError as exc:
        if mode != "reduce-overhead":
            raise ValueError(f"Unsupported compile_train_batch_mode: {mode}") from exc
        if "reduce-overhead" not in compiled_forward_backward_batch_cache:
            compiled_forward_backward_batch_cache["reduce-overhead"] = torch.compile(
                forward_backward_batch_uncompiled,
                dynamic=False,
                mode="reduce-overhead",
            )
        return compiled_forward_backward_batch_cache["reduce-overhead"]


def train_batch(train_state: TrainState, batch: dict[str, Tensor], **kwargs):
    metrics = forward_backward_batch(train_state, batch, torch.tensor(1.0, device=batch["inputs"].device), **kwargs)
    train_state.optim.step()
    train_state.optim.zero_grad()
    return metrics


def train_batch_uncompiled(train_state: TrainState, batch: dict[str, Tensor], **kwargs):
    metrics = forward_backward_batch_uncompiled(train_state, batch, torch.tensor(1.0, device=batch["inputs"].device), **kwargs)
    train_state.optim.step()
    train_state.optim.zero_grad()
    return metrics


def _add_metrics(total_metrics: Optional[dict[str, tuple[Tensor, Tensor]]], metrics: dict[str, tuple[Tensor, Tensor]]) -> dict[str, tuple[Tensor, Tensor]]:
    if total_metrics is None:
        return {name: (value_sum.detach(), divisor.detach()) for name, (value_sum, divisor) in metrics.items()}

    for name, (value_sum, divisor) in metrics.items():
        total_sum, total_divisor = total_metrics[name]
        total_metrics[name] = (total_sum + value_sum.detach(), total_divisor + divisor.detach())
    return total_metrics


def _supervised_token_count(config: PretrainConfig, rank: int, batch: dict[str, Tensor]) -> Tensor:
    count = (batch["labels"] != IGNORE_LABEL_ID).sum().to(torch.float32)
    if dist.is_available() and dist.is_initialized():
        if config.resume_trace:
            trace_print(config, rank, f"supervised_count_all_reduce_begin local={count.item()}")
        dist.all_reduce(count, op=dist.ReduceOp.AVG)
        if config.resume_trace:
            trace_print(config, rank, f"supervised_count_all_reduce_end avg={count.item()}")
    return count


def prewarm_cycle_variants(config, train_state, batches):
    """Compile the full pool on retained real batches, with no training update."""
    from models.cycle_schedule import scheme_pool
    import random
    import numpy as np
    arch = arch_dict(config)
    if (arch.get('cycle_variants', 'off') == 'off' or not config.compile_train_batch
            or not config.cycle_variants_prewarm or getattr(train_state, '_cycles_prewarmed', False)):
        return None
    validate_cycle_config(config)
    if train_state.carry is not None:
        raise ValueError('Cycle prewarm requires stateless training')
    pool = scheme_pool(arch.get('bp_max_steps', 5))
    needed = len(pool) * max(1, len(batches)) + 8
    if os.environ.get('TORCH_DYNAMO_CACHE_SIZE'):
        if int(os.environ['TORCH_DYNAMO_CACHE_SIZE']) < needed:
            raise ValueError(f'Cycle prewarm needs TORCH_DYNAMO_CACHE_SIZE >= {needed}')
    else:
        torch._dynamo.config.cache_size_limit = max(torch._dynamo.config.cache_size_limit, needed)
    torch._dynamo.config.accumulated_recompile_limit = max(
        torch._dynamo.config.accumulated_recompile_limit, needed * 4)
    params = list(train_state.model.parameters())
    # Gradients are normally None at launch, but preserve them for standalone callers.
    gradients = [None if p.grad is None else p.grad.detach().clone() for p in params]
    buffers = [(b, b.detach().clone()) for b in train_state.model.buffers()]
    python_rng, numpy_rng = random.getstate(), np.random.get_state()
    device = batches[0]['inputs'].device
    devices = [device.index if device.index is not None else torch.cuda.current_device()] if device.type == 'cuda' else []
    from torch._dynamo.utils import counters
    before_graphs = counters['stats']['unique_graphs']
    started = time.monotonic()
    warmed = []
    try:
        with torch.random.fork_rng(devices=devices):
            backward = compiled_forward_backward_batch(config.compile_train_batch_mode)
            for h, l in pool:
                for batch in batches:
                    train_state.optim.zero_grad(set_to_none=True)
                    backward(train_state, batch, torch.ones((), device=device),
                             H_cycles=h, L_cycles=l, bp_steps=h*(l+1))
                warmed.append([h, l])
            synchronize_device(device)
    finally:
        random.setstate(python_rng)
        np.random.set_state(numpy_rng)
        with torch.no_grad():
            for buffer, saved in buffers:
                buffer.copy_(saved)
        for param, gradient in zip(params, gradients):
            param.grad = gradient
        train_state.carry = None
    report = dict(sampler_version=1, schemes=warmed, representative_batches=len(batches),
                  seconds=time.monotonic()-started,
                  unique_graphs=counters['stats']['unique_graphs']-before_graphs,
                  cache_size_limit=torch._dynamo.config.cache_size_limit,
                  step=train_state.step,
                  memory=memory_stats_for_device(device))
    train_state._cycles_prewarmed = True
    train_state._cycle_prewarm_report = report
    if config.checkpoint_path:
        rank = dist.get_rank() if dist.is_available() and dist.is_initialized() else 0
        path = Path(config.checkpoint_path) / f'cycle_prewarm.rank{rank}.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2, default=str) + '\n')
    return report


from models.optimizer_lifecycle import accumulated_step_lifecycle


@accumulated_step_lifecycle
def train_accumulated_batches(
    config: PretrainConfig,
    rank: int,
    train_state: TrainState,
    batches: list[dict[str, Tensor]],
    use_compiled: bool,
    zero_grad_after_step: bool = True,
    optimizer_step_enabled: bool = True,
    **kwargs,
) -> tuple[dict[str, tuple[Tensor, Tensor]], bool]:
    trace_print(config, rank, f"train_accumulated_begin step={train_state.step} microbatches={len(batches)} compiled={use_compiled}")
    if config.gradient_skip_norm is not None and train_state.carry is not None:
        raise RuntimeError(
            "gradient_skip_norm currently supports only models with no persistent carry; "
            "a skipped stateful batch needs explicit carry rollback semantics"
        )
    supervised_counts = [_supervised_token_count(config, rank, batch) for batch in batches]
    total_supervised = torch.stack(supervised_counts).sum().clamp_min(1.0)
    schemes = step_schemes(config, train_state.step, len(batches), kwargs.get("bp_steps"))
    if schemes is not None:
        if train_state.carry is not None:
            raise ValueError("Cycle sampling requires stateless training")
        counts = weighted_call_counts(schemes, [float(x.item()) for x in supervised_counts])
        if optimizer_step_enabled:
            update_auto_module_rates(config, train_state.model, train_state.optim,
                                     kwargs["bp_steps"], counts)
    backward_step = (
        compiled_forward_backward_batch(config.compile_train_batch_mode)
        if use_compiled
        else forward_backward_batch_uncompiled
    )

    trace_print(config, rank, f"zero_grad_begin step={train_state.step}")
    train_state.optim.zero_grad()
    trace_print(config, rank, f"zero_grad_end step={train_state.step}")
    metrics = None
    use_hsdp_reduce_scatter = (
        isinstance(train_state.model, FSDPModule)
        and config.fsdp_accumulation_sync_mode == "reduce_scatter"
        and config.fsdp_shard_degree is not None
        and dist.is_available()
        and dist.is_initialized()
        and config.fsdp_shard_degree < dist.get_world_size()
    )
    try:
        for microbatch_idx, (batch, supervised_count) in enumerate(zip(batches, supervised_counts), start=1):
            is_final_microbatch = microbatch_idx == len(batches)
            sync_context = nullcontext()
            if isinstance(train_state.model, DistributedDataParallel) and not is_final_microbatch:
                sync_context = train_state.model.no_sync()
            elif isinstance(train_state.model, FSDPModule):
                if use_hsdp_reduce_scatter:
                    train_state.model.set_requires_gradient_sync(True, recurse=True)
                    train_state.model.set_requires_all_reduce(is_final_microbatch, recurse=True)
                else:
                    train_state.model.set_requires_gradient_sync(is_final_microbatch, recurse=True)

            loss_scale = supervised_count / total_supervised
            if config.resume_trace:
                trace_print(
                    config,
                    rank,
                    f"forward_backward_begin step={train_state.step} microbatch={microbatch_idx} loss_scale={loss_scale.item()}",
                )
            with sync_context:
                call_kwargs = dict(kwargs)
                if schemes is not None:
                    h, l = schemes[microbatch_idx - 1]
                    call_kwargs.update(H_cycles=h, L_cycles=l, bp_steps=h*(l+1))
                metrics = _add_metrics(metrics, backward_step(train_state, batch, loss_scale, **call_kwargs))
            trace_print(config, rank, f"forward_backward_end step={train_state.step} microbatch={microbatch_idx}")
    finally:
        if isinstance(train_state.model, FSDPModule):
            train_state.model.set_requires_gradient_sync(True, recurse=True)
            train_state.model.set_requires_all_reduce(True, recurse=True)

    if schemes is not None:
        one = total_supervised.new_ones(())
        for name, value in (("h_calls", counts[0]), ("l_calls", counts[1]),
                            ("bp_budget", kwargs["bp_steps"]),
                            ("h_cycles", sum(h for h, l in schemes) / len(schemes)),
                            ("l_cycles", sum(l for h, l in schemes) / len(schemes))):
            metrics["cycles/" + name] = (one * value, one)
        for h, l in set(schemes):
            metrics[f"cycles/draw_h{h}_l{l}"] = (one * schemes.count((h, l)), one)
    stability_diagnostics = kwargs.get("stability_diagnostics")
    if stability_diagnostics is not None:
        stability_diagnostics.record_model_state(
            unwrap_model(train_state.model), train_state.optim
        )
        stability_diagnostics.finalize(
            detailed_wandb=config.stability_diagnostics_wandb_detailed
        )

    if not optimizer_step_enabled:
        if zero_grad_after_step:
            train_state.optim.zero_grad()
        assert metrics is not None
        return metrics, False

    # Prelude uses exact AdamW, including epsilon: convert the FSDP SUM
    # representation to the supervised-token mean before clipping/optimization.
    prelude_mean_gradients = (
        config.arch.name == 'prelude@PreludeModel'
        and isinstance(train_state.model, FSDPModule)
        and dist.is_available() and dist.is_initialized()
    )
    if prelude_mean_gradients:
        with torch.no_grad():
            for parameter in train_state.model.parameters():
                if parameter.grad is not None:
                    parameter.grad.div_(dist.get_world_size())

    optimizer_step_skipped = False
    if config.gradient_clip_norm is not None or config.gradient_skip_norm is not None:
        summed_gradient_scale = 1.0
        if not prelude_mean_gradients and isinstance(train_state.model, FSDPModule) and dist.is_available() and dist.is_initialized():
            # This FSDP2 path intentionally disables gradient division because
            # Adam is scale-invariant. Keep the public clipping threshold in
            # mean-gradient units so it remains comparable to DDP/non-sharded
            # training and independent of world size.
            summed_gradient_scale = float(dist.get_world_size())
        clip_metrics = clip_grad_norm_mean_units(
            train_state.model.parameters(),
            max_norm=(
                config.gradient_clip_norm
                if config.gradient_clip_norm is not None
                else config.gradient_skip_norm
            ),
            summed_gradient_scale=summed_gradient_scale,
        )
        assert metrics is not None
        one = clip_metrics.total_norm.new_ones(())
        metrics["grad_norm"] = (clip_metrics.total_norm.detach(), one)
        if config.gradient_clip_norm is not None:
            metrics.update({
                "grad_clip_coefficient": (clip_metrics.clip_coefficient.detach(), one),
                "grad_clipped": (clip_metrics.clipped.detach(), one),
            })
        if config.gradient_skip_norm is not None:
            skip_tensor = (
                clip_metrics.total_norm > clip_metrics.total_norm.new_tensor(config.gradient_skip_norm)
            ).to(torch.int32)
            if dist.is_available() and dist.is_initialized():
                # The norm should already agree, but MAX guarantees identical
                # control flow at a threshold despite rank-local roundoff.
                dist.all_reduce(skip_tensor, op=dist.ReduceOp.MAX)
            optimizer_step_skipped = bool(skip_tensor.item())
            metrics["optimizer_step_skipped"] = (
                skip_tensor.to(dtype=clip_metrics.total_norm.dtype),
                one,
            )

    update_probe = None
    if config.experiment_update_probe_interval and train_state.step % config.experiment_update_probe_interval == 0:
        if config.experiment_metrics_output is None:
            raise ValueError("Update probes require experiment_metrics_output")
        from models.experiment_diagnostics import ParameterUpdateProbe
        update_probe = ParameterUpdateProbe(train_state.model)
    if optimizer_step_skipped:
        trace_print(config, rank, f"optim_step_skipped step={train_state.step}")
    else:
        trace_print(config, rank, f"optim_step_begin step={train_state.step}")
        train_state.optim.step()
        trace_print(config, rank, f"optim_step_end step={train_state.step}")
    if update_probe is not None:
        from models.experiment_diagnostics import append_jsonl
        updates = update_probe.finish(next(train_state.model.parameters()).device)
        if rank == 0:
            append_jsonl(str(config.experiment_metrics_output) + ".updates.jsonl", {
                "step": train_state.step,
                "optimizer_step_skipped": optimizer_step_skipped,
                "includes_weight_decay": True,
                "parameters": updates,
            })
    if zero_grad_after_step:
        trace_print(config, rank, f"zero_grad_after_step_begin step={train_state.step}")
        train_state.optim.zero_grad()
        trace_print(config, rank, f"zero_grad_after_step_end step={train_state.step}")
    assert metrics is not None
    trace_print(
        config,
        rank,
        f"train_accumulated_end step={train_state.step} optimizer_step_skipped={optimizer_step_skipped}",
    )
    return metrics, optimizer_step_skipped


@torch.inference_mode()
def validate_batches(
    config: PretrainConfig,
    rank: int,
    train_state: TrainState,
    val_iter,
    num_batches: int,
    device: torch.device,
    local_batch_size: int,
    **kwargs,
) -> Optional[dict[str, tuple[Tensor, Tensor]]]:
    if num_batches <= 0:
        return None

    was_training = train_state.model.training
    train_state.model.eval()
    old_carry = train_state.carry
    with torch.device(device):
        train_state.carry = initial_model_carry(train_state.model, local_batch_size, dtype=train_state.fwd_bwd_dtype)

    metrics = None
    for _ in range(num_batches):
        try:
            batch, batch_info = next(val_iter)
        except StopIteration:
            break
        batch = move_batch_to_device(batch, device)
        batch_info.pop("resume_info", None)
        batch = prepare_prefixlm_batch(
            batch | {k: wrap_tensor(torch.tensor(v, device="cpu")) for k, v in batch_info.items()}
        )
        device_type = batch["inputs"].device.type
        use_autocast = (
            (device_type in ("mps", "cpu") and train_state.fwd_bwd_dtype != torch.float32)
            or (device_type == "cuda" and train_state.use_cuda_autocast)
        )
        with torch.autocast(device_type=device_type, dtype=train_state.fwd_bwd_dtype, enabled=use_autocast, cache_enabled=False):
            train_state.carry, _, batch_metrics = train_state.model(batch=batch, carry=train_state.carry, **kwargs)
        metrics = _add_metrics(metrics, batch_metrics)

    train_state.carry = old_carry
    if was_training:
        train_state.model.train()
    return metrics


@torch.inference_mode()
def reduce_metrics(local_metrics: dict[str, Tensor], prefix: str):
    metric_keys = list(sorted(local_metrics.keys()))  # Sort keys to guarantee all processes use the same order.
    # Reduce and reconstruct
    metric_values = torch.stack([local_metrics[k][0] for k in metric_keys] + [local_metrics[k][1] for k in metric_keys])
    if dist.is_available() and dist.is_initialized():
        dist.reduce(metric_values, dst=0)
    # Split and normalize
    metrics, metrics_div = metric_values.chunk(2, dim=-1)
    metrics = (metrics / metrics_div).cpu().numpy().tolist()
    return {prefix + name: metrics[idx] for idx, name in enumerate(metric_keys)}


def save_code_and_config(config: PretrainConfig, train_metadata: V1DatasetMeta):
    if config.checkpoint_path is None or wandb.run is None:
        return

    os.makedirs(config.checkpoint_path, exist_ok=True)

    # Copy code
    code_list = [
        get_model_source_path(config.arch.name)
    ]
    for code_file in code_list:
        if code_file is not None:
            code_name = os.path.basename(code_file)

            shutil.copy(code_file, os.path.join(config.checkpoint_path, code_name))

    # Dump config as yaml
    with open(os.path.join(config.checkpoint_path, "all_config.yaml"), "wt") as f:
        yaml.dump(config.model_dump(), f)
    with open(os.path.join(config.checkpoint_path, "train_metadata.yaml"), "wt") as f:
        yaml.dump(train_metadata.model_dump(), f)

    # Log code
    wandb.run.log_code(config.checkpoint_path)


def save_checkpoint_metadata(
    config: PretrainConfig,
    train_state: TrainState,
    tag: str,
    epoch: int,
    batch_in_epoch: int,
    rank: int,
    checkpoint_kind: str,
    local_batch_size: int,
    resume_info: Optional[dict[str, int]] = None,
    batch_in_epoch_exact: bool = True,
    carry_policy: Literal["none", "per_rank"] = "per_rank",
):
    if config.checkpoint_path is None or rank != 0:
        return

    metadata = {
        "tag": tag,
        "checkpoint_kind": checkpoint_kind,
        "checkpoint_format": config.checkpoint_format,
        "step": train_state.step,
        "epoch": epoch,
        "batch_in_epoch": batch_in_epoch,
        "batch_in_epoch_exact": batch_in_epoch_exact,
        "gradient_accumulation_steps": config.gradient_accumulation_steps,
        "global_batch_size": config.global_batch_size,
        "local_batch_size": local_batch_size,
        "data_path": config.data.path,
        "homogeneous_categories": getattr(config.data, 'homogeneous_categories', False),
        "optimizer": getattr(config, 'optimizer', 'adam_atan2'),
        "seed": config.seed,
        "world_size": dist.get_world_size() if dist.is_available() and dist.is_initialized() else 1,
        "local_world_size": int(os.environ.get("LOCAL_WORLD_SIZE", 1)),
        "carry_policy": carry_policy,
        "carry_schema_version": 1,
        "cycle_sampling": cycle_contract(config, getattr(train_state, "total_steps", config.training_total_steps)),
        "fsdp_shard_degree": config.fsdp_shard_degree,
        "fsdp_reshard_after_forward": config.fsdp_reshard_after_forward,
        "fsdp_accumulation_sync_mode": config.fsdp_accumulation_sync_mode,
    }
    if config.arch.name == 'prelude@PreludeModel':
        from models.prelude import training_contract
        metadata['prelude_training_contract'] = training_contract(config, train_state.total_steps)
    if hasattr(train_state, '_cycle_resume_contract_change'):
        metadata['cycle_sampling_continuation'] = train_state._cycle_resume_contract_change
    if config.lr_rewarm_steps:
        metadata['lr_rewarm'] = rewarm_metadata(config)
    if config.lr_piecewise_points is not None:
        metadata['lr_piecewise_points'] = config.lr_piecewise_points
    if resume_info is not None:
        metadata.update({
            "global_row_start_in_epoch": int(resume_info["global_row_start"]),
            "global_row_cursor_in_epoch": int(resume_info["global_row_end"]),
            "global_numseq": int(resume_info["global_numseq"]),
            "global_batch_totlen": int(resume_info["global_batch_totlen"]),
        })
    metadata_path = os.path.join(config.checkpoint_path, f"checkpoint_state_{tag}.json")
    temporary_path = f"{metadata_path}.tmp"
    with open(temporary_path, "wt") as f:
        json.dump(metadata, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary_path, metadata_path)


def save_train_checkpoint(
    config: PretrainConfig,
    train_state: TrainState,
    tag: str,
    epoch: int,
    batch_in_epoch: int,
    rank: int,
    checkpoint_kind: str = "regular",
    local_batch_size: int = 0,
    resume_info: Optional[dict[str, int]] = None,
    batch_in_epoch_exact: bool = True,
):
    if config.checkpoint_path is None:
        return

    from training_suspend.checkpoint_diagnostics import phase
    if torch.cuda.is_available():
        # DCP object collectives can lazily allocate NCCL P2P buffers outside
        # PyTorch's allocator. Release unused training cache before that setup.
        with phase("checkpoint.release_cache", tag=tag, step=train_state.step):
            torch.cuda.synchronize()
            torch.cuda.empty_cache()
    with phase("checkpoint.payload", tag=tag, step=train_state.step, kind=checkpoint_kind):
        if config.checkpoint_format == "sharded":
            save_sharded_train_state(config, train_state, tag)
        elif config.checkpoint_format == "unsharded":
            save_unsharded_train_state(config, train_state, tag, rank)
        else:
            raise ValueError(f"Unsupported checkpoint_format: {config.checkpoint_format}")

    carry_policy: Literal["none", "per_rank"] = "none" if train_state.carry is None else "per_rank"
    if carry_policy == "per_rank":
        torch.save(train_state.carry, os.path.join(config.checkpoint_path, f"carry_{tag}.{rank}.pt"))
    if dist.is_available() and dist.is_initialized():
        with phase("checkpoint.barrier", tag=tag, step=train_state.step):
            dist.barrier()
    with phase("checkpoint.metadata", tag=tag, step=train_state.step):
        save_checkpoint_metadata(
            config,
            train_state,
            tag,
            epoch,
            batch_in_epoch,
            rank,
            checkpoint_kind,
            local_batch_size,
            resume_info,
            batch_in_epoch_exact,
            carry_policy,
        )


def _ephemeral_step_from_name(name: str) -> Optional[int]:
    patterns = (
        r"^fsdp2_ephemeral_step_(\d+)$",
        r"^unsharded_ephemeral_step_(\d+)\.pt$",
        r"^carry_ephemeral_step_(\d+)\.\d+\.pt$",
        r"^checkpoint_state_ephemeral_step_(\d+)\.json$",
        r"^ephemeral_step_(\d+)\.pt$",
    )
    for pattern in patterns:
        match = re.fullmatch(pattern, name)
        if match is not None:
            return int(match.group(1))
    return None


def remove_stale_ephemeral_checkpoints(config: PretrainConfig, keep_tag: str, rank: int):
    if config.checkpoint_path is None:
        return
    if dist.is_available() and dist.is_initialized():
        dist.barrier()
    if rank == 0:
        keep_step: Optional[int] = None
        keep_match = re.fullmatch(r"ephemeral_step_(\d+)", keep_tag)
        if keep_match is not None:
            keep_step = int(keep_match.group(1))

        removed_steps: set[int] = set()
        for entry in os.scandir(config.checkpoint_path):
            step = _ephemeral_step_from_name(entry.name)
            if step is None or step == keep_step:
                continue
            if entry.is_dir(follow_symlinks=False):
                shutil.rmtree(entry.path)
            else:
                os.remove(entry.path)
            removed_steps.add(step)

        if removed_steps:
            print(
                f"Removed stale ephemeral checkpoints: {', '.join(f'ephemeral_step_{step}' for step in sorted(removed_steps))}",
                flush=True,
            )
    if dist.is_available() and dist.is_initialized():
        dist.barrier()


def load_synced_config(hydra_config: DictConfig, rank: int) -> PretrainConfig:
    objects = [None]
    if rank == 0:
        config = PretrainConfig(**OmegaConf.to_container(hydra_config, resolve=True))  # type: ignore

        # Naming
        if config.project_name is None:
            config.project_name = f"{Path(config.data.path).stem.capitalize()} HLM-torch"
        if config.run_name is None:
            config.run_name = os.environ.get("MLP_TASK_NAME", f"{config.arch.name.split('@')[-1]} {coolname.generate_slug(2)}")  # pyright: ignore[reportPrivateImportUsage]
        if config.checkpoint_path is None:
            config.checkpoint_path = os.path.join("checkpoints", config.project_name, config.run_name)

        objects = [config]

    if dist.is_available() and dist.is_initialized():
        dist.broadcast_object_list(objects, src=0)
    return objects[0]  # type: ignore


def move_batch_to_device(batch: dict[str, Tensor], device: torch.device) -> dict[str, Tensor]:
    return {name: tensor.to(device, non_blocking=device.type == "cuda") for name, tensor in batch.items()}


def format_mib(value: int) -> str:
    return f"{value / 1024 / 1024:.3f} MiB"


def format_memory_stats(stats: dict[str, int]) -> str:
    return " ".join(f"{name}={format_mib(value)}" for name, value in stats.items())


def maybe_log_memory(step: int, label: str, device: torch.device, enabled: bool) -> None:
    if not enabled:
        return
    stats = memory_stats_for_device(device)
    if not stats:
        return
    print(f"[{device.type} memory] step={step} {label}: {format_memory_stats(stats)}", flush=True)


def maybe_empty_cache(step: int, device: torch.device, interval: int) -> None:
    if interval <= 0 or step % interval != 0:
        return
    before = memory_stats_for_device(device)
    empty_accelerator_cache(device)
    synchronize_device(device)
    after = memory_stats_for_device(device)
    if not before and not after:
        return
    changes = []
    for name in sorted(before.keys() | after.keys()):
        changes.append(f"{name} {format_mib(before.get(name, 0))}->{format_mib(after.get(name, 0))}")
    print(f"[{device.type} empty_cache] step={step}: {' '.join(changes)}", flush=True)


@torch.no_grad()
def distributed_state_fingerprint(
    config: PretrainConfig,
    train_state: TrainState,
    device: torch.device,
) -> dict[str, dict[str, float]]:
    """Return compact distributed checksums for benchmark parity comparisons."""
    buckets: dict[str, list[Tensor]] = {"parameters": []}
    for param in train_state.model.parameters():
        buckets["parameters"].append(param)
    for state in train_state.optim.state.values():
        for key, value in state.items():
            if torch.is_tensor(value) and value.is_floating_point():
                buckets.setdefault(f"optimizer/{key}", []).append(value)

    world_size = dist.get_world_size() if dist.is_available() and dist.is_initialized() else 1
    replica_factor = 1
    if config.fsdp_shard_degree is not None and dist.is_available() and dist.is_initialized():
        replica_factor = world_size // config.fsdp_shard_degree

    result: dict[str, dict[str, float]] = {}
    for name, tensors in sorted(buckets.items()):
        sums = torch.zeros(4, dtype=torch.float64, device=device)
        maximum = torch.zeros(1, dtype=torch.float64, device=device)
        for tensor in tensors:
            local = tensor.to_local() if hasattr(tensor, "to_local") else tensor
            if local.device != device:
                local = local.to(device)
            sums[0] += local.sum(dtype=torch.float64)
            sums[1] += local.abs().sum(dtype=torch.float64)
            sums[2] += (local * local).sum(dtype=torch.float64)
            sums[3] += local.numel()
            if local.numel():
                maximum.copy_(torch.maximum(maximum, local.abs().max().to(torch.float64).reshape(1)))
        if dist.is_available() and dist.is_initialized():
            dist.all_reduce(sums, op=dist.ReduceOp.SUM)
            dist.all_reduce(maximum, op=dist.ReduceOp.MAX)
        normalization = world_size if name == "optimizer/step" else replica_factor
        sums /= normalization
        result[name] = {
            "sum": sums[0].item(),
            "abs_sum": sums[1].item(),
            "square_sum": sums[2].item(),
            "numel": sums[3].item(),
            "abs_max": maximum.item(),
        }
    return result


@hydra.main(config_path="config", config_name="cfg_pretrain", version_base=None)
def launch(hydra_config: DictConfig):
    WORLD_SIZE = 1
    RANK = 0
    DEVICE_ID = 0
    requested_accelerator = OmegaConf.select(hydra_config, "accelerator_type", default="sm100")

    # Initialize distributed training if in distributed environment (e.g. torchrun)
    if "LOCAL_RANK" in os.environ:
        if requested_accelerator in ("mps", "cpu", "none"):
            raise RuntimeError(f"accelerator_type={requested_accelerator} supports single-process training only.")
        # Initialize distributed, default device and dtype
        dist.init_process_group(backend="nccl")

        WORLD_SIZE = dist.get_world_size()
        RANK = dist.get_rank()
        DEVICE_ID = int(os.environ["LOCAL_RANK"])

        torch.cuda.set_device(DEVICE_ID)

    # Load sync'ed config
    config = load_synced_config(hydra_config, rank=RANK)
    set_accelerator_type(config.accelerator_type)
    device = torch_device_for_accelerator(config.accelerator_type, local_rank=DEVICE_ID)
    suspend_hook = None
    if config.suspend_control_dir:
        from training_suspend.runtime import SuspendHook
        suspend_hook = SuspendHook(
            config.suspend_control_dir, config.suspend_after_steps, device,
            config.suspend_poll_interval_steps, config.suspend_wait_poll_seconds,
        )

    # Seed RNGs to ensure consistency
    torch.random.manual_seed(config.seed + RANK)

    # --- Training
    local_batch_size = config.global_batch_size // (WORLD_SIZE * config.gradient_accumulation_steps)
    trace_print(config, RANK, "init_train_begin")
    train_state, train_loader, train_metadata = init_train(config, rank=RANK, world_size=WORLD_SIZE, device=device)
    trace_print(config, RANK, "init_train_end")
    val_loader = None
    val_iter = None
    if config.data.validation_path is not None and config.validation_interval > 0 and config.validation_batches > 0:
        val_loader, _ = create_dataloader(
            config,
            local_batch_size,
            drop_last_batch=False,
            rank=RANK,
            world_size=WORLD_SIZE,
            dataset_path=config.data.validation_path,
        )
        val_iter = iter(val_loader)
    resume_state = load_train_checkpoint(config, train_state, rank=RANK, local_batch_size=local_batch_size)
    if resume_state is not None and suspend_hook is not None:
        # Static boundaries already covered by the disk checkpoint must not
        # replay as an immediate suspension on the first resumed step.
        suspend_hook.consumed.update(s for s in suspend_hook.queue if s <= train_state.step)
        suspend_hook.queue = [s for s in suspend_hook.queue if s > train_state.step]
        if RANK == 0:
            suspend_hook.save_queue()
    resolve_rewarm(config, train_state.step if resume_state is not None else None,
                   load_checkpoint_metadata(config.resume_checkpoint_path, resume_state.tag)
                   if resume_state is not None and config.lr_rewarm_steps else {})
    lr_cooldown = None
    if config.lr_cooldown_checkpoint is not None:
        from models.epoch_lr_cooldown import EpochLRCooldown
        lr_cooldown = EpochLRCooldown(config.lr_cooldown_checkpoint, config.data.path,
                                     train_state.step, config.lr_min_ratio)
    if train_state.step > train_state.total_steps:
        raise ValueError(
            f"Loaded checkpoint step {train_state.step} exceeds training_total_steps "
            f"{train_state.total_steps}"
        )
    start_epoch = 1
    skip_batches = 0
    batch_in_epoch_exact = True
    if resume_state is not None:
        start_epoch = resume_state.start_epoch
        skip_batches = resume_state.skip_batches
        batch_in_epoch_exact = resume_state.resume_mode == "batch"
        trace_print(config, RANK, f"set_epoch_begin epoch_index={start_epoch - 1}")
        train_loader.dataset.set_epoch(start_epoch - 1)
        trace_print(config, RANK, f"set_epoch_end epoch_index={start_epoch - 1}")
        if resume_state.start_row_cursor is not None:
            trace_print(config, RANK, f"set_start_row_cursor_begin row_cursor={resume_state.start_row_cursor}")
            train_loader.dataset.set_start_row_cursor(resume_state.start_row_cursor)
            trace_print(config, RANK, f"set_start_row_cursor_end row_cursor={resume_state.start_row_cursor}")
        else:
            trace_print(config, RANK, f"set_start_batch_begin skip_batches={skip_batches}")
            train_loader.dataset.set_start_batch(skip_batches)
            trace_print(config, RANK, f"set_start_batch_end skip_batches={skip_batches}")
        if RANK == 0:
            print(
                f"Resumed from {config.resume_checkpoint_path} ({config.checkpoint_format}:{resume_state.tag}): "
                f"step={train_state.step}, start_epoch={start_epoch}, skip_batches={skip_batches}, "
                f"resume_mode={resume_state.resume_mode}, row_cursor={resume_state.start_row_cursor}",
                flush=True,
            )

    # Optional per-step timing for benchmarking (only active with max_steps).
    bench_step_times: list[float] = []
    bench_last_time: Optional[float] = None
    bench_last_metrics: dict[str, float] = {}
    bench_metric_history: list[dict[str, float | int]] = []

    # Progress bar and logger
    progress_bar = None
    if RANK == 0:
        progress_bar = tqdm.tqdm(total=train_state.total_steps, initial=train_state.step)

        wandb.init(
            project=config.project_name,
            name=config.run_name,
            id=config.wandb_run_id,
            resume=config.wandb_resume,
            config=config.model_dump() | {"train_metadata": train_metadata.model_dump()},
            settings=wandb.Settings(_disable_stats=True),
        )  # type: ignore
        training_wandb = TrainingWandbLogger(wandb)
        num_params = sum(x.numel() for x in train_state.model.parameters())
        if resume_state is None:
            training_wandb.log({"num_params": num_params}, train_state.step)
        else:
            wandb.run.summary["num_params"] = num_params  # type: ignore[union-attr]
        save_code_and_config(config, train_metadata)

    # Training Loop
    stop_after_step_reached = (
        config.stop_after_step is not None
        and train_state.step >= config.stop_after_step
    )
    if stop_after_step_reached and RANK == 0:
        print(
            f"stop_after_step={config.stop_after_step} already reached at "
            f"step={train_state.step}; exiting without another optimizer step",
            flush=True,
        )
    consecutive_gradient_skips = 0
    gradient_skip_stop_reached = False
    for epoch in range(start_epoch, config.epochs + 1):
        if stop_after_step_reached or gradient_skip_stop_reached:
            break
        print (f"[Rank {RANK}, World Size {WORLD_SIZE}]: Epoch {epoch}")
        trace_print(config, RANK, f"epoch_begin epoch={epoch}")

        # ############ Train Iter
        train_state.model.train()
        accumulation_batches: list[dict[str, Tensor]] = []
        accumulation_resume_info: Optional[dict[str, int]] = None
        batch_start = skip_batches + 1 if skip_batches > 0 else 1
        trace_print(config, RANK, f"dataloader_iter_begin epoch={epoch} batch_start={batch_start}")
        for batch_in_epoch, (batch, batch_info) in enumerate(train_loader, start=batch_start):
            if config.resume_trace and batch_in_epoch == batch_start:
                trace_print(config, RANK, f"first_batch_yielded batch_in_epoch={batch_in_epoch}")
            batch = move_batch_to_device(batch, device)
            if config.resume_trace and batch_in_epoch == batch_start:
                trace_print(config, RANK, f"first_batch_moved batch_in_epoch={batch_in_epoch}")
            resume_info = batch_info.pop("resume_info", None)
            accumulation_batches.append(
                prepare_prefixlm_batch(batch | {k: wrap_tensor(torch.tensor(v, device="cpu")) for k, v in batch_info.items()})
            )
            if resume_info is not None:
                accumulation_resume_info = resume_info
            epoch_tail = (config.data.preserve_epoch_tail and resume_info is not None
                          and resume_info.get("epoch_end", False))
            if len(accumulation_batches) < config.gradient_accumulation_steps and not epoch_tail:
                continue

            prewarm_cycle_variants(config, train_state, accumulation_batches)
            train_state.step += 1            
            cooldown_ratio = (lr_cooldown.ratio(epoch, accumulation_resume_info)
                              if lr_cooldown is not None else None)
            lr = update_lr(config, train_state, cooldown_ratio)
            trace_print(config, RANK, f"optimizer_step_start step={train_state.step} batch_in_epoch={batch_in_epoch} lr={lr}")
            # Extra train arguments (such as BP warmup etc.)
            train_extra_args = compute_train_extra_args(train_state.model, train_state)
            update_auto_module_rates(config, train_state.model, train_state.optim, train_extra_args.get('bp_steps'))
            backbone = getattr(unwrap_model(train_state.model), "model", None)
            if hasattr(backbone, "configure_gate_updates"):
                backbone.configure_gate_updates(train_state.optim, train_extra_args['bp_steps'])
            trace_print(config, RANK, f"train_extra_args step={train_state.step} {train_extra_args}")
            stability_diagnostics = None
            if (
                config.stability_diagnostics_interval > 0
                and train_state.step % config.stability_diagnostics_interval == 0
            ):
                diagnostics_output = config.stability_diagnostics_output or os.path.join(
                    config.checkpoint_path or "logs", "stability_diagnostics.jsonl"
                )
                stability_diagnostics = StabilityDiagnostics(
                    step=train_state.step,
                    rank=RANK,
                    output_path=diagnostics_output,
                    context={
                        "epoch": epoch,
                        "batch_in_epoch": batch_in_epoch,
                        "bp_steps": train_extra_args.get("bp_steps"),
                        "lr": lr,
                        "global_batch_size": config.global_batch_size,
                        "gradient_accumulation_steps": config.gradient_accumulation_steps,
                        "distributed_strategy": config.distributed_strategy,
                        "fwd_bwd_dtype": config.fwd_bwd_dtype,
                        "gradient_clip_norm": config.gradient_clip_norm,
                        "gradient_skip_norm": config.gradient_skip_norm,
                    },
                )
            train_call_args = dict(train_extra_args)
            if config.experiment_metrics_output is not None:
                synchronize_device(device)
                experiment_start = time.perf_counter()
            maybe_log_memory(
                train_state.step,
                "before_train",
                device,
                config.memory_log_interval > 0 and train_state.step % config.memory_log_interval == 0,
            )
            if stability_diagnostics is not None:
                if train_state.carry is not None:
                    raise RuntimeError(
                        "stability diagnostics shadow replay currently requires a stateless carry"
                    )
                rng_devices = (
                    [device.index] if device.type == "cuda" and device.index is not None else []
                )
                with torch.random.fork_rng(devices=rng_devices):
                    diagnostic_batches = [
                        diagnostic_prefixlm_batch(
                            batch,
                            max_tokens=config.stability_diagnostics_max_tokens_per_microbatch,
                        )
                        for batch in accumulation_batches
                    ]
                    train_accumulated_batches(
                        config,
                        RANK,
                        train_state,
                        diagnostic_batches,
                        use_compiled=False,
                        optimizer_step_enabled=False,
                        **train_extra_args,
                        stability_diagnostics=stability_diagnostics,
                    )
            if config.experiment_metrics_output is not None:
                synchronize_device(device)
                experiment_train_start = time.perf_counter()
            _prof = None
            if _PROF_TRACE_DIR and _PROF_START_STEP and train_state.step == _PROF_START_STEP:
                _prof = torch.profiler.profile(
                    activities=[torch.profiler.ProfilerActivity.CPU, torch.profiler.ProfilerActivity.CUDA],
                )
                _prof.start()
            metrics, optimizer_step_skipped = train_accumulated_batches(
                config,
                RANK,
                train_state,
                accumulation_batches,
                config.compile_train_batch,
                **train_call_args,
            )
            if _prof is not None and train_state.step == _PROF_STOP_STEP:
                _prof.stop()
                os.makedirs(_PROF_TRACE_DIR, exist_ok=True)
                _trace = os.path.join(_PROF_TRACE_DIR, f"rank{RANK}_steps{_PROF_START_STEP}_{_PROF_STOP_STEP}.json")
                _prof.export_chrome_trace(_trace)
                print(f"[prof] wrote {_trace}", flush=True)
                if RANK == 0:
                    _table = _prof.key_averages().table(sort_by="cuda_time_total", row_limit=30)
                    print(f"[prof] rank 0 key averages (steps {_PROF_START_STEP}-{_PROF_STOP_STEP}):\n{_table}", flush=True)
                _prof = None
            accumulation_batches = []
            if config.experiment_metrics_output is not None:
                synchronize_device(device)
                experiment_train_end = time.perf_counter()
            if stability_diagnostics is not None and RANK == 0:
                training_wandb.log(
                    stability_diagnostics.wandb_summary
                    | stability_diagnostics.wandb_detailed,
                    optimizer_step=train_state.step,
                )
            if config.gradient_skip_norm is not None:
                if optimizer_step_skipped:
                    consecutive_gradient_skips += 1
                else:
                    consecutive_gradient_skips = 0
                metric_reference = next(iter(metrics.values()))[0]
                metric_one = metric_reference.new_ones(())
                metrics["consecutive_gradient_skips"] = (
                    metric_reference.new_tensor(float(consecutive_gradient_skips)),
                    metric_one,
                )
                gradient_skip_stop_reached = (
                    optimizer_step_skipped
                    and consecutive_gradient_skips >= config.gradient_skip_max_consecutive
                )
                if optimizer_step_skipped and RANK == 0:
                    skipped_grad_norm = float(metrics["grad_norm"][0].item())
                    print(
                        f"Skipped optimizer step {train_state.step}: gradient norm "
                        f"{skipped_grad_norm:.6g} exceeded "
                        f"gradient_skip_norm={config.gradient_skip_norm}; "
                        f"consecutive={consecutive_gradient_skips}/"
                        f"{config.gradient_skip_max_consecutive}",
                        flush=True,
                    )
                if gradient_skip_stop_reached and RANK == 0:
                    print(
                        "Maximum consecutive gradient skips reached; saving a regular "
                        "checkpoint and exiting cleanly",
                        flush=True,
                    )

            if config.max_steps is not None and RANK == 0:
                synchronize_device(device)
                now = time.perf_counter()
                if bench_last_time is not None:
                    bench_step_times.append(now - bench_last_time)
                bench_last_time = now
            maybe_log_memory(
                train_state.step,
                "after_train",
                device,
                config.memory_log_interval > 0 and train_state.step % config.memory_log_interval == 0,
            )
            maybe_empty_cache(train_state.step, device, config.empty_cache_interval)

            if train_state.step % config.log_interval == 0 or optimizer_step_skipped or config.experiment_metrics_output is not None:
                trace_print(config, RANK, f"reduce_metrics_begin step={train_state.step}")
                metrics = reduce_metrics(metrics, prefix="train/")
                trace_print(config, RANK, f"reduce_metrics_end step={train_state.step}")
                if RANK == 0:
                    metrics.update(module_lr_metrics(config, lr, train_extra_args.get('bp_steps'), getattr(train_state.optim, '_cycle_call_counts', None)))
                    if hasattr(backbone, "gate_alpha"):
                        metrics["train/gate_alpha"] = float(backbone.gate_alpha.item())
                        metrics["train/lr_gates"] = lr
                    if config.experiment_metrics_output is not None:
                        from models.experiment_diagnostics import append_jsonl
                        append_jsonl(config.experiment_metrics_output, {
                            "step": train_state.step, "epoch": epoch,
                            "batch_in_epoch": batch_in_epoch, "train/lr": lr,
                            **train_extra_args, **metrics,
                            "training_seconds": experiment_train_end - experiment_train_start,
                            "probe_seconds": experiment_train_start - experiment_start,
                        })
                    bench_last_metrics = dict(metrics)
                    if config.max_steps is not None:
                        bench_metric_history.append({"step": train_state.step, **metrics})
                    progress_bar.update(train_state.step - progress_bar.n)  # type: ignore
                    trace_print(config, RANK, f"wandb_log_begin step={train_state.step}")
                    training_wandb.log(metrics | train_extra_args | {"train/lr": lr}, train_state.step)
                    trace_print(config, RANK, f"wandb_log_end step={train_state.step}")

            if (
                val_loader is not None
                and val_iter is not None
                and train_state.step % config.validation_interval == 0
            ):
                val_metrics = validate_batches(
                    config,
                    RANK,
                    train_state,
                    val_iter,
                    config.validation_batches,
                    device,
                    local_batch_size,
                    **train_extra_args,
                )
                if val_metrics is None:
                    val_iter = iter(val_loader)
                    val_metrics = validate_batches(
                        config,
                        RANK,
                        train_state,
                        val_iter,
                        config.validation_batches,
                        device,
                        local_batch_size,
                        **train_extra_args,
                    )
                if val_metrics is not None:
                    val_metrics = reduce_metrics(val_metrics, prefix="val/")
                    if RANK == 0:
                        if config.experiment_metrics_output:
                            from models.experiment_diagnostics import append_jsonl
                            append_jsonl(config.experiment_metrics_output + ".validation.jsonl",
                                         {"step": train_state.step, **val_metrics})
                        training_wandb.log(val_metrics, train_state.step)

            del metrics

            stop_after_step_reached = (
                config.stop_after_step is not None
                and train_state.step >= config.stop_after_step
            )
            saved_regular_step_checkpoint = False
            regular_interval_reached = (
                config.checkpoint_step_interval is not None
                and train_state.step % config.checkpoint_step_interval == 0
            )
            if regular_interval_reached or stop_after_step_reached or gradient_skip_stop_reached:
                save_train_checkpoint(config, train_state, f"step_{train_state.step}", epoch, batch_in_epoch, RANK, local_batch_size=local_batch_size, resume_info=accumulation_resume_info, batch_in_epoch_exact=batch_in_epoch_exact)
                saved_regular_step_checkpoint = True

            if config.ephemeral_checkpoint_step_interval is not None and train_state.step % config.ephemeral_checkpoint_step_interval == 0:
                if saved_regular_step_checkpoint:
                    remove_stale_ephemeral_checkpoints(config, f"step_{train_state.step}", RANK)
                else:
                    ephemeral_tag = f"ephemeral_step_{train_state.step}"
                    save_train_checkpoint(config, train_state, ephemeral_tag, epoch, batch_in_epoch, RANK, checkpoint_kind="ephemeral", local_batch_size=local_batch_size, resume_info=accumulation_resume_info, batch_in_epoch_exact=batch_in_epoch_exact)
                    remove_stale_ephemeral_checkpoints(config, ephemeral_tag, RANK)

            if suspend_hook is not None:
                def save_suspend_checkpoint():
                    if not saved_regular_step_checkpoint:
                        save_train_checkpoint(config, train_state, f"step_{train_state.step}", epoch, batch_in_epoch, RANK, local_batch_size=local_batch_size, resume_info=accumulation_resume_info, batch_in_epoch_exact=batch_in_epoch_exact)
                    return str(Path(config.checkpoint_path) / f"checkpoint_state_step_{train_state.step}.json")

                suspend_hook.after_step(
                    train_state.step, save_suspend_checkpoint,
                    stopping=stop_after_step_reached or gradient_skip_stop_reached or (
                        config.max_steps is not None and train_state.step >= config.max_steps
                    ),
                )

            if stop_after_step_reached or gradient_skip_stop_reached or (
                config.max_steps is not None and train_state.step >= config.max_steps
            ):
                break

        skip_batches = 0

        if stop_after_step_reached or gradient_skip_stop_reached or (
            config.max_steps is not None and train_state.step >= config.max_steps
        ):
            break

        ############ EVAL STACK: TBD TODO

        ############ Checkpointing
        if (epoch % config.checkpoint_interval == 0) or (epoch == config.epochs):
            save_train_checkpoint(config, train_state, f"epoch_{epoch}", epoch, 0, RANK, local_batch_size=local_batch_size, batch_in_epoch_exact=True)

    benchmark_fingerprint = None
    if config.max_steps is not None and config.benchmark_state_fingerprint:
        benchmark_fingerprint = distributed_state_fingerprint(config, train_state, device)

    # Benchmark summary (rank 0 only, when max_steps was set).
    if config.max_steps is not None and RANK == 0 and bench_step_times:
        # Drop the first couple of measured intervals as warmup (compile/MIOPEN tuning).
        warmup = min(2, len(bench_step_times) - 1) if len(bench_step_times) > 1 else 0
        steady = bench_step_times[warmup:]
        sorted_steady = sorted(steady)
        median = sorted_steady[len(sorted_steady) // 2]
        summary = {
            "world_size": WORLD_SIZE,
            "nnodes": int(os.environ.get("NNODES", os.environ.get("SLURM_JOB_NUM_NODES", 0))),
            "global_batch_size": config.global_batch_size,
            "gradient_accumulation_steps": config.gradient_accumulation_steps,
            "measured_steps": len(bench_step_times),
            "warmup_dropped": warmup,
            "median_step_seconds": median,
            "mean_step_seconds": sum(steady) / len(steady),
            "min_step_seconds": min(steady),
            "max_step_seconds": max(steady),
            "all_step_seconds": bench_step_times,
            "last_metrics": bench_last_metrics,
            "metric_history": bench_metric_history,
        }
        if benchmark_fingerprint is not None:
            summary["state_fingerprint"] = benchmark_fingerprint
        bench_path = os.environ.get("BENCH_OUTPUT")
        if bench_path:
            with open(bench_path, "w") as f:
                json.dump(summary, f, indent=2)
        print(f"[bench] {json.dumps({k: v for k, v in summary.items() if k != 'all_step_seconds'})}", flush=True)

    # finalize
    if dist.is_initialized():
        dist.destroy_process_group()
    wandb.finish()


if __name__ == "__main__":
    launch()
