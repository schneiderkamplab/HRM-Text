from pathlib import Path
import json,hashlib,shutil,subprocess
base=Path(__file__).resolve().parent;work=Path('/var/tmp/mimir-gguf-v18-work')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
revision=subprocess.check_output(['git','-C','llama.cpp','rev-parse','HEAD'],text=True).strip()
for name in ['DFM-Mimir-v1.8','DFM-Mimir-v1.8-Mini']:
 folder=base/(name+'-GGUF');source=base.parent/'mimir-v1.8-20261116'/name
 validation=json.loads((folder/'validation.json').read_text());assert len(validation['artifacts'])==3
 weights=json.loads((base/(name+'-weights.json')).read_text());assert weights['pass']
 validation['bf16_weight_verification']=weights
 (folder/'validation.json').write_text(json.dumps(validation,indent=2,ensure_ascii=False)+'\n')
 manifest=json.loads((folder/(name.lower()+'-bf16.manifest.json')).read_text())
 provenance={'source_repo':validation['source_repo'],'source_revision':validation['source_revision'],'source_hashes':validation['source_hashes'],'converter_repo':'https://github.com/schneiderkamplab/llama.cpp','converter_revision':revision,'bf16_export':manifest,'quantization_source':name.lower()+'-bf16.gguf','quantizer_sha256':sha(work/'build/bin/llama-quantize'),'client_sha256':sha(work/'build/bin/mimir-chat'),'quantization_threads':8,'quantizations':['Q8_0','Q4_K_M'],'qualification_scripts':{p.name:sha(p) for p in [base/'qualify.py',base/'verify_weights.py']}}
 (folder/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
 shutil.copyfile(source/'LICENSE',folder/'LICENSE')
 (folder/'SHA256SUMS').write_text(''.join(a['sha256']+'  '+a['file']+'\n' for a in validation['artifacts']))
 rows='\n'.join('| ['+a['file']+'](./'+a['file']+') | '+q+' | '+f"{a['bytes']/1e9:.2f} GB"+' |' for a,q in zip(validation['artifacts'],['BF16','Q8_0','Q4_K_M']))
 card=f'''---
language:
- da
- en
license: apache-2.0
base_model: {validation['source_repo']}
base_model_relation: quantized
pipeline_tag: text-generation
tags:
- gguf
- llama-cpp
- hrm_text
- prefix-lm
- danish
---

# {name} — GGUF

Official GGUF conversions of [{name}](https://huggingface.co/{validation['source_repo']}) from Danish Foundation Models. See the source model card for training, evaluation, intended uses and limitations.

| File | Precision | Download size |
|---|---|---:|
{rows}

Download one file. Each contains its tokenizer and chat template. Both quantized variants were produced directly from BF16; Q4_K_M uses mixed precision. Download size is not runtime memory use.

```sh
hf download danish-foundation-models/{name}-GGUF {name.lower()}-q4_k_m.gguf --local-dir ./{name.lower()}
```

## Runtime

Use the DFM Mimir app or [patched llama.cpp with HRM-Text/PrefixLM support](https://github.com/schneiderkamplab/llama.cpp/tree/{revision}). Stock llama.cpp, Ollama and arbitrary GGUF runtimes are not qualified for this architecture. Use the embedded Mimir chat template. The trained context length is **4096 tokens**.

The tokenizer is loaded directly from the source tokenizer.json, as during training. The files preserve the exact source chat template, PrefixLM configuration and all 256 byte-fallback tokens. GGUF pre-tokenization is `gemma4`.

## Provenance and validation

- Source revision: `{validation['source_revision']}`.
- Converter/native runtime revision: `{revision}`.
- All {weights['checked_tensors']} BF16 export tensors independently compared exactly against source weights after the required tensor splitting and precision representation.
- Every precision passes **724 tokenizer/decoder/chat-template cases** and **19 independent training-tokenizer audit cases**.
- Every precision passes short Danish and English CPU generation checks using the embedded template, a 1024-token context and a 32-token reply budget.
- [Validation](./validation.json), [provenance](./provenance.json) and [SHA-256 checksums](./SHA256SUMS).

These are bounded artifact checks, not full quantized quality benchmarks. This release was tested on Linux CPU; no new Metal, CUDA or mobile qualification was performed. Published source-model benchmark results should not be treated as measured results for these quantizations.

License: [Apache 2.0](./LICENSE), inherited from the source model.
'''
 (folder/'README.md').write_text(card)
 print(name,'packaged',flush=True)
