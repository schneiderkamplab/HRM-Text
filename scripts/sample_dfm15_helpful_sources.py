"""Sample actual DFM15 epoch targets for assistant-manual refusal review."""
import argparse,hashlib,json,re
from pathlib import Path
import numpy as np
from tokenizers import Tokenizer
from build_daen_mixture_tokenizer import ORIGINAL
from prepare_daen_sources import load,save,sha

FAMILIES = '''allenai_tulu_v2_sft_mixture allenai_tulu_v2_sft_long_mixture dolci_instruct_sft_no_tools nemotron_instruction_reasoning_off no_robots synquid_wildchat_100k_qwen_messages dfm8-openhermes-en dfm8-openhermes-da kobprof_skolegpt_instruct danish_persona_chats croco_munin_da_sft dfm12-smoltalk2-chat-en dfm12-ultrachat-nl dfm12-dolci-nl dfm12-dolci-pl dfm12-dolci-sv dfm12-dolci-translated-de dfm12-dolci-translated-fr dfm12-dolci-translated-es dfm12-trustllm-en dfm12-trustllm-da dfm12-trustllm-de dfm12-identity-xl-full-bp-en dfm12-identity-xl-full-bp-da ai_arena_udtraek ai_arenaen_preferred arena_expert5k arena_human_preference_100k arena_human_preference_140k arena_human_preference_55k helpsteer3_edit helpsteer3_preference dfm14-en-instruction-r1 dfm14-en-instruction-r2 dfm14-zh-instruction-r1 dfm14-ja-instruction-r1 faroese-dyna-instruct icelandic-dyna-instruct dfm_dyna_instruct'''.split()

def main():
    parser=argparse.ArgumentParser(__doc__);parser.add_argument('--expanded',action='store_true');args=parser.parse_args()
    out=Path('data/dfm15-helpful/source-sampling-expanded-v1' if args.expanded else 'data/dfm15-helpful/source-sampling-v1')
    if out.exists():raise FileExistsError(out)
    mpath=Path('data/dfm15-daen/v1/sources.json');m=load(mpath);root=Path(m['sampled']['15'])
    fields=('inst_start','inst_len','resp_start','resp_len')
    a={k:np.load(root/'epoch_0'/(k+'.npy'),mmap_mode='r') for k in fields}
    tok=Tokenizer.from_file(str(ORIGINAL));tokens=np.load(root/'tokens.npy',mmap_mode='r')
    rng=np.random.default_rng(20261127);candidate=np.unique(rng.integers(0,len(a['inst_start']),size=5_000_000));rng.shuffle(candidate)
    ids=np.searchsorted(np.array([e['end'] for e in m['entries']],dtype=np.uint64),a['inst_start'][candidate],side='right')
    families=np.array([e['name'].split('__')[0] for e in m['entries']]);samples=[];coverage={}
    selected=FAMILIES
    limit=5
    if args.expanded:
        selected=sorted({f for f in families if f not in FAMILIES and (re.match(r'dfm12-(trustllm|dolci|eu-instruct)',f) or re.match(r'dfm14-[a-z]{2}-instruction-',f) or (f.startswith('dfm13_') and ('openhermes' in f or 'tlpc_grounded_chat' in f)))})
        limit=3
    for family in selected:
        chosen=candidate[np.isin(ids,np.flatnonzero(families==family))]
        seen=set();n=0
        for row in chosen:
            coords=tuple(int(a[k][row]) for k in fields)
            if coords in seen:continue
            seen.add(coords);sid=int(np.searchsorted([e['end'] for e in m['entries']],coords[0],side='right'));e=m['entries'][sid]
            # Existing dedicated refusal source is already established; inspect other dyna subsets.
            if family=='dfm_dyna_instruct' and 'da-refusals' in e['name']:continue
            inst=tok.decode(tokens[coords[0]:coords[0]+coords[1]].tolist(),skip_special_tokens=False)
            resp=tok.decode(tokens[coords[2]:coords[2]+coords[3]].tolist(),skip_special_tokens=False)
            samples.append(dict(id=f'{family}:{n}',family=family,source=e['name'],epoch=0,epoch_row=int(row),coords=coords,prompt=inst,response=resp,
                                text_sha256=hashlib.sha256((inst+'\0'+resp).encode()).hexdigest()))
            n+=1
            if n==limit:break
        coverage[family]=n
    save(out/'samples.json',samples)
    save(out/'receipt.json',dict(seed=20261127,candidate_draws=5_000_000,limit_per_family=limit,coverage=coverage,
         scope='Actual epoch_0 assistant targets, unique token coordinates; full relevant prompt/history preserved. Other dyna subsets exclude already identified da-refusals.',
         limitations='Small random occurrence sample, not a census or proof of absence; repeated source policies affect candidate prevalence.',
         manifest_sha256=sha(mpath),tokenizer_sha256=sha(ORIGINAL),samples_sha256=sha(out/'samples.json'),script_sha256=sha(Path(__file__))))
    print(json.dumps(coverage),flush=True)
if __name__=='__main__':main()
