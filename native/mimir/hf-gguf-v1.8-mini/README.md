---
language:
- da
- en
license: apache-2.0
base_model: danish-foundation-models/DFM-Mimir-v1.8-Mini
base_model_relation: quantized
pipeline_tag: text-generation
tags:
- gguf
- llama-cpp
- hrm_text
- prefix-lm
- danish
---

# DFM-Mimir-v1.8-Mini — GGUF

Official GGUF conversions of [DFM-Mimir-v1.8-Mini](https://huggingface.co/danish-foundation-models/DFM-Mimir-v1.8-Mini) from Danish Foundation Models. See the source model card for training, evaluation, intended uses and limitations.

| File | Precision | Download size |
|---|---|---:|
| [dfm-mimir-v1.8-mini-bf16.gguf](./dfm-mimir-v1.8-mini-bf16.gguf) | BF16 | 1.42 GB |
| [dfm-mimir-v1.8-mini-q8_0.gguf](./dfm-mimir-v1.8-mini-q8_0.gguf) | Q8_0 | 0.76 GB |
| [dfm-mimir-v1.8-mini-q4_k_m.gguf](./dfm-mimir-v1.8-mini-q4_k_m.gguf) | Q4_K_M | 0.49 GB |

Download one file. Each contains its tokenizer and chat template. Both quantized variants were produced directly from BF16; Q4_K_M uses mixed precision. Download size is not runtime memory use.

```sh
hf download danish-foundation-models/DFM-Mimir-v1.8-Mini-GGUF dfm-mimir-v1.8-mini-q4_k_m.gguf --local-dir ./dfm-mimir-v1.8-mini
```

## Runtime

Use the DFM Mimir app or [patched llama.cpp with HRM-Text/PrefixLM support](https://github.com/schneiderkamplab/llama.cpp/tree/1c979346d78804cf1635a509b3b689a58e5a2546). Stock llama.cpp, Ollama and arbitrary GGUF runtimes are not qualified for this architecture. Use the embedded Mimir chat template. The trained context length is **4096 tokens**.

The tokenizer is loaded directly from the source tokenizer.json, as during training. The files preserve the exact source chat template, PrefixLM configuration and all 256 byte-fallback tokens. GGUF pre-tokenization is `gemma4`.

## Provenance and validation

- Source revision: `bb9e93c076a2db1e14f63c3c93447dbb8abf4119`.
- Converter/native runtime revision: `1c979346d78804cf1635a509b3b689a58e5a2546`.
- All 99 BF16 export tensors independently compared exactly against source weights after the required tensor splitting and precision representation.
- Every precision passes **724 tokenizer/decoder/chat-template cases** and **19 independent training-tokenizer audit cases**.
- Every precision passes short Danish and English CPU generation checks using the embedded template, a 1024-token context and a 32-token reply budget.
- [Validation](./validation.json), [provenance](./provenance.json) and [SHA-256 checksums](./SHA256SUMS).

These are bounded artifact checks, not full quantized quality benchmarks. This release was tested on Linux CPU; no new Metal, CUDA or mobile qualification was performed. Published source-model benchmark results should not be treated as measured results for these quantizations.

License: [Apache 2.0](./LICENSE), inherited from the source model.
