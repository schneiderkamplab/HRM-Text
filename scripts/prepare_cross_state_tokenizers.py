"""Create tokenizer-only client artifacts for native cross-state serving."""
import argparse,hashlib,json,shutil
from pathlib import Path
import yaml

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def prepare(report_path,config_path):
    from transformers import AutoTokenizer,PreTrainedTokenizerFast
    from tokenizers import Tokenizer
    report=json.loads(report_path.read_text());config=yaml.safe_load(config_path.read_text())
    data=Path(config['data']['path']);metadata=json.loads((data/'metadata.json').read_text())
    canonical=Path(metadata['tokenizer_info']['tokenizer_path']);native=Tokenizer.from_file(str(canonical))
    candidates=[Path(v['source']) for v in report['tokenizer_targets'].values()]
    source=next(p for p in candidates if (p/'tokenizer.json').is_file() and (p/'tokenizer_config.json').is_file())
    previous=AutoTokenizer.from_pretrained(source,local_files_only=True)
    special={name:getattr(previous,name) for name in ['bos_token','eos_token','pad_token','unk_token'] if getattr(previous,name) is not None}
    original=PreTrainedTokenizerFast(tokenizer_file=str(canonical),**special)
    template=Path(metadata['tokenizer_info']['chat_template_path'])
    original.chat_template=template.read_text()
    canonical_export=report_path.parent/'canonical-tokenizer';canonical_export.mkdir(exist_ok=True)
    original.save_pretrained(canonical_export)
    tokenizer_config=canonical_export/'tokenizer_config.json';body=json.loads(tokenizer_config.read_text());body['fix_mistral_regex']=False
    tokenizer_config.write_text(json.dumps(body,indent=2)+'\n')
    source=canonical_export
    samples=['Hej verden!','ÆØÅ æøå — dansk, svensk og norsk.','a\n\n b\t1234567890','<start_of_turn>user\nHvad er 2+2?<end_of_turn>\n<start_of_turn>model\n','á é í ó ú þ ð','\u00a0\u200b🙂']
    for text in samples:
        if original.encode(text,add_special_tokens=False)!=native.encode(text,add_special_tokens=False).ids:
            raise ValueError('Client tokenizer differs from actual training tokenizer')
    files=[p for p in source.iterdir() if p.is_file() and (p.name.startswith('tokenizer') or p.name in ('special_tokens_map.json','added_tokens.json','chat_template.jinja'))]
    receipts={}
    for target,identity in report['tokenizer_targets'].items():
        dst=Path(target);dst.mkdir(parents=True,exist_ok=True)
        if (dst/'model.safetensors').exists():raise ValueError('Tokenizer namespace contains model weights')
        for path in files:shutil.copy2(path,dst/path.name)
        loaded=AutoTokenizer.from_pretrained(dst,local_files_only=True)
        for text in samples:
            if loaded.encode(text,add_special_tokens=False)!=native.encode(text,add_special_tokens=False).ids:raise ValueError('Copied tokenizer mismatch')
        receipt=dict(kind='native_serving_tokenizer_only',checkpoint=identity['checkpoint'],tag=identity['tag'],model_weights_exported=False,
            source=str(source),canonical_tokenizer=str(canonical),canonical_sha256=digest(canonical),files={p.name:digest(p) for p in files})
        (dst/'scheduler_export_source.json').write_text(json.dumps(receipt,indent=2)+'\n');receipts[target]=receipt
    path=report_path.parent/'tokenizer-preflight.json';path.write_text(json.dumps(dict(status='passed',samples=len(samples),artifacts=receipts),indent=2)+'\n');print(path)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('report',type=Path);p.add_argument('config',type=Path);a=p.parse_args();prepare(a.report,a.config)
