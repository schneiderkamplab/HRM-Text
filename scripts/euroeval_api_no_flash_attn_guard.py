#!/usr/bin/env python3
"""Run EuroEval API benchmarking without tripping its flash_attn import guard.

This wrapper is for API-only evaluation where EuroEval talks to a separate
OpenAI-compatible server. The HRM server process still sees the normal
environment, including FA4. Only this EuroEval process hides `flash_attn` from
EuroEval's package-compatibility check.
"""

from __future__ import annotations

import importlib.util
import os
import sys

if __name__ == "__main__":
    os.environ.update(HF_HUB_OFFLINE="1", HF_DATASETS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")

# NLTK refuses to load data from group/world-writable directories
# (security check against planted files). The default shared-filesystem
# umask here is 0002, which makes every created directory g+w. Force a
# private umask so cache/nltk_data and its contents are owner-writable
# only. Must happen before any download or cache creation.
os.umask(0o022)


_real_find_spec = importlib.util.find_spec


def _find_spec_without_flash_attn(name: str, *args, **kwargs):
    if name == "flash_attn" or name.startswith("flash_attn."):
        return None
    return _real_find_spec(name, *args, **kwargs)


importlib.util.find_spec = _find_spec_without_flash_attn

from euroeval.benchmark_modules.litellm import LiteLLMModel  # noqa: E402
from euroeval_json_output_compat import install_json_output_guard  # noqa: E402

install_json_output_guard(LiteLLMModel)

if __name__ == "__main__":
    from euroeval import data_loading
    from euroeval_offline import offline_loader

    data_loading.load_dataset = offline_loader(data_loading.load_dataset)

if max_concurrent_calls := os.environ.get("EUROEVAL_MAX_CONCURRENT_CALLS"):
    from euroeval.benchmark_modules.litellm import LiteLLMModel  # noqa: E402

    _real_litellm_init = LiteLLMModel.__init__

    def _init_with_max_concurrent_calls(self, *args, **kwargs):
        _real_litellm_init(self, *args, **kwargs)
        self.buffer["max_concurrent_calls"] = int(max_concurrent_calls)

    LiteLLMModel.__init__ = _init_with_max_concurrent_calls

from euroeval.cli import benchmark  # noqa: E402


if __name__ == "__main__":
    from euroeval_cli_compat import dataset_only_selectors
    sys.argv[1:] = dataset_only_selectors(sys.argv[1:])
    sys.exit(benchmark())
