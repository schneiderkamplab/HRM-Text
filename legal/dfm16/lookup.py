"""Look up an offset or dataset, including supporting findings and source row references."""
import argparse
from bisect import bisect_right
import gzip
import hashlib
import json
from itertools import islice
from pathlib import Path

import numpy as np
from build import HERE, ROOT, compact, load, require, sha


def records(path):
    with gzip.open(path,'rt') as f:
        yield from map(json.loads,f)


def ultradata_example(directory,local):
    from miromind_query_origins import read
    from ultradata_target_counts import read_indices

    registry = load(HERE/'reservoir-lineage.json')['sources']['openbmb/UltraData-SFT-2605']['shards']
    rec = next((r for r in registry if ROOT/r['directory']==directory),None)
    if rec is None:
        return None
    loc = rec['directory']
    def shard(name):
        return next(v for v in read(name)['shards'] if v['directory']==loc)
    counts = shard('ultradata-target-counts.json.gz')
    a,b,c,d = read_indices(Path(rec['original']))
    target = int(a.searchsorted(local,side='right'))-1
    require(0<=target<len(a) and a[target]<=local<c[target]+d[target],'outside original UltraData targets')
    sizes = np.ones(counts['inputs'],dtype=np.int64)
    for pos,n in counts['target_count_exceptions']:
        sizes[pos] = n
    ends = sizes.cumsum()
    require(ends[-1]==len(a),'original UltraData target count mismatch')
    pos = int(ends.searchsorted(target,side='right'))
    source = ROOT/rec['source']
    require(sha(source)==counts['source_sha256'],'UltraData source changed')
    with source.open('rb') as f:
        example = json.loads(next(islice(f,pos,None)))
    targets = [j for j,m in enumerate(example['messages']) if m['role']=='assistant' and
               ((m.get('content') or '').strip() or m.get('tool_calls')) and example.get('target_message_index') in (None,j)]
    require(len(targets)==sizes[pos],'UltraData message count mismatch')
    ordinal = target-(int(ends[pos-1]) if pos else 0)
    ref = example['provenance']
    query = shard('ultradata-query-sources.json.gz')
    require(query['sha256']==counts['source_sha256'],'UltraData label source changed')
    labels = query['source_label_runs']
    upstream = labels[bisect_right(labels,pos,key=lambda run:run[0])-1][1]
    raw = shard('ultradata-publisher-messages.json.gz')
    method = 'exact_messages'
    if pos in raw['mismatches']:
        conversion = read('ultradata-publisher-conversion.json.gz')
        method = 'unresolved' if any(r[:2]==[loc,pos] for r in conversion['unresolved']) else 'exact_after_conversion'
    result = dict(original_target=target,input_row=pos,field='inst' if local<c[target] else 'resp',
                  shard=str(directory),target_message_index=targets[ordinal],provenance=ref,query_source=upstream,
                  source_locator=rec['source']+'#row='+str(pos),publisher_message_comparison=method,
                  omitted_from_reservoir=target in counts['omitted_target_indices'])
    if not result['omitted_from_reservoir']:
        selected = np.load(directory/'inst_start.npy',mmap_mode='r')
        i = int(selected.searchsorted(a[target]))
        require(i<len(selected) and selected[i]==a[target],'selected UltraData index mismatch')
        result['row'] = i
    return result


def parliamentary_example(locator, row, evidence):
    path = HERE/'folketing-document-origins'/(locator+'.json')
    receipt = load(path)
    register = HERE/'folketing-source-document-ids.json.gz'
    index = path.with_suffix('.npz')
    for item in (path,register,index):
        require(evidence[str(item.relative_to(ROOT))]==sha(item),'parliamentary source evidence changed')
    require(receipt['index_sha256']==sha(index),'parliamentary document index changed')
    with gzip.open(register,'rb') as f:
        ids = json.load(f)
    with np.load(index) as f:
        first = tuple(f['document_chunk'][row].tolist())
    options = sorted({first,*(tuple(v) for v in receipt['additional_candidates'].get(str(row),[]))})
    return dict(source_locator='https://doi.org/10.5279/dk-ra-14004',
                source_windows=[dict(document_id=ids[d],source_row=d,window=j) for d,j in options],
                attribution_notice='legal/dfm16/folketing-attribution-notice.json')


def dbpedia_ni_example(locator, row, offset, evidence):
    notice_file = HERE/'dbpedia-ni-attribution.json'
    require(sha(notice_file)==evidence[str(notice_file.relative_to(ROOT))],'DBpedia notice changed')
    notice = load(notice_file)
    def read_reference(name):
        path = HERE/name
        require(sha(path)==notice['evidence'][name],'DBpedia attribution evidence changed')
        if path.suffix=='.gz':
            with gzip.open(path) as f:
                return json.load(f)
        return load(path)
    name, = [name for name in notice['natural_instructions'] if name in locator]
    start,mid,end,hits = read_reference('dbpedia-ni-input-origins.json.gz')['locators'][locator][row]
    require(start<=offset<end,'DBpedia offset and native row disagree')
    rows = read_reference('dbpedia-ni-sources.json.gz')['tasks'][name]['rows']
    titles = read_reference('dbpedia-ni-titles.json')['rows'] if name.startswith('task630_') else {}
    used = sorted({key for _,_,keys in hits for key in keys})
    return dict(attribution_notice=str(notice_file.relative_to(ROOT)),task_source=notice['natural_instructions'][name],
                inputs=[dict(normalized_prompt_characters=[a,b],source_input_ids=keys) for a,b,keys in hits],
                input_origins={key:dict(abstract_sources=[dict(split=s,publisher_row=i,title=t,category_index=c)
                                                         for s,i,t,c in rows[key]],
                                        **({'presented_title':titles[key]} if key in titles else {})) for key in used})


def opus_example(locator,row,offset,evidence):
    import pyarrow.parquet as pq

    def checked(name):
        path = HERE/name
        require(sha(path)==evidence[str(path.relative_to(ROOT))],'OPUS lookup evidence changed')
        return load(path)
    locators = checked('opus-physical-sources.json')['locators']
    physical = locators[locator]
    acquired = checked('opus-acquisition-check.json')
    publisher = checked('opus-publisher-source.json')
    require(acquired['raw_sha256']==publisher['sha256'],'OPUS acquisition differs')
    runs = physical['runs']
    index = bisect_right(runs,row,key=lambda r:r[0])-1
    _,lo,corpus = runs[index]
    hi = runs[index+1][1] if index+1<len(runs) else physical['end']
    require(index>=0 and lo<=offset<hi,'OPUS corpus and native row disagree')
    family,name = locator.split('__',1)
    if family=='opus':
        pair = row//2
        skips = acquired['skipped_raw_rows']
        raw_row = pair+bisect_right([v-i for i,v in enumerate(skips)],pair)
    else:
        path = ROOT/'data/converted_sources'/family/name
        require(sha(path)==acquired['repaired'][name]['sha256']==physical['source_sha256'],'OPUS conversion differs')
        parquet = pq.ParquetFile(path)
        pos = row
        for group in range(parquet.num_row_groups):
            length = parquet.metadata.row_group(group).num_rows
            if pos<length:
                raw_row = parquet.read_row_group(group,columns=['source_row']).column(0)[pos].as_py()
                break
            pos -= length
        else:
            raise ValueError('missing OPUS source row')
    result = dict(opus_corpus=corpus,acquisition_row=raw_row,translation_direction='en-da' if row%2 else 'da-en',
                  acquisition_file=publisher['file'],acquisition_revision=publisher['revision'])
    document_file = HERE/'opus-document-origins.json.gz'
    document_key = str(document_file.relative_to(ROOT))
    if corpus in ('DGT','EUbookshop') and document_key in evidence:
        require(sha(document_file)==evidence[document_key],'OPUS document evidence changed')
        with gzip.open(document_file) as f:
            document_map = json.load(f)
        require(document_map['physical_sha256']==evidence[str((HERE/'opus-physical-sources.json').relative_to(ROOT))],
                'OPUS document map belongs to another conversion')
        legacy = locators['opus__opus_da_en.parquet']
        first, = [r[0]//2 for r in legacy['runs'] if r[2]==corpus]
        skips = acquired['skipped_raw_rows']
        raw_first = first+bisect_right([v-i for i,v in enumerate(skips)],first)
        pairs = legacy['rows_by_corpus'][corpus]//2
        require(bisect_right(skips,raw_first+pairs-1)==bisect_right(skips,raw_first-1),
                'OPUS document lookup needs skipped-row mapping')
        ordinal = raw_row-raw_first
        require(0<=ordinal<pairs,'OPUS release row outside corpus')
        docs = document_map['corpora'][corpus]
        doc_index = bisect_right(docs['release_row_runs'],ordinal,key=lambda r:r[0])-1
        doc = docs['release_row_runs'][doc_index][1]
        result.update(release_row=ordinal,opus_document_index=doc,opus_document_pair=docs['source_pairs'][doc],
                      opus_release_sha256=docs['release_sha256'])
    if corpus=='ELRC-4248-NTEU_TierA':
        result['attribution_notice']='legal/dfm16/opus-nteu-release.json'
    return result


def source_example(span, offset, publisher_coverage=None, evidence=None):
    directory = ROOT/span['locator']
    if span['stage'] == 'dfm11':
        directory = ROOT/'data/tokenized_dfm11'/span['locator']
    if span['stage'] == 'dfm13':
        directory = ROOT/'data/tokenized_dfm13_additions'/span['locator']
    if span['stage'] in ('dfm14','dfm15-addition'):
        from build import MANIFEST
        manifest = load(MANIFEST)
        indexed = (r for r in manifest['ranges'] if r['stage'] in ('dfm11','dfm14','dfm15-addition'))
        for r, header in zip(indexed,(h for h in manifest['header_inventory'] if h['tokens']),strict=True):
            if r['start'] == span['start']:
                directory = Path(header['path']).parent
                break
    if not (directory/'inst_start.npy').is_file():
        return None
    local = offset-span.get('shard_start', span['start'])
    if publisher_coverage=='legal/dfm16/ultradata-publisher-coverage.json':
        return ultradata_example(directory,local)
    for role in ('inst','resp'):
        starts, lengths = (np.load(directory/(role+'_'+k+'.npy'),mmap_mode='r') for k in ('start','len'))
        matches = np.flatnonzero((starts <= local) & (starts+lengths > local))
        if len(matches):
            i = int(matches[0])
            result = dict(row=i, field=role, shard=str(directory))
            if evidence and directory.name.startswith(('opus__','opus_da_en_repaired__')) and 'legal/dfm16/opus-physical-sources.json' in evidence:
                result.update(opus_example(directory.name,i,offset,evidence))
            if evidence and any(f'__task{i}_dbpedia_14_' in directory.name for i in range(629,634)) and 'legal/dfm16/dbpedia-ni-attribution.json' in evidence:
                result.update(dbpedia_ni_example(directory.name,i,offset,evidence))
            if evidence and 'folketingets-dokumenter-' in directory.name and 'legal/dfm16/folketing-acquired-document-coverage.json' in evidence:
                result.update(parliamentary_example(directory.name,i,evidence))
            if directory.name.endswith('__wiki_bio_who.parquet') and directory.name.startswith('flan__t0_'):
                path = HERE/'wikibio-targets.npy'
                receipt = load(HERE/'wikibio-targets.json')
                require(sha(path)==receipt['ranges_sha256'],'WikiBio index changed')
                articles = np.load(path,mmap_mode='r')
                j = np.searchsorted(articles[:,1],offset,side='right')
                if j<len(articles) and articles[j,0]<=offset<articles[j,1]:
                    page = int(articles[j,2])
                    url = 'https://en.wikipedia.org/wiki/index.php?curid='+str(page)
                    result.update(wikipedia_page_id=page,source_locator=url,contributors=url+'&action=history',
                                  original_split=receipt['splits'][int(articles[j,3])])
            if 'dfm16_qiaojin_pubmedqa' in directory.parts:
                index = HERE/'pubmedqa-article-ranges.npy'
                require(sha(index)==load(HERE/'pubmedqa-lineage.json')['ranges_sha256'],'article index changed')
                articles = np.load(index,mmap_mode='r')
                j = np.searchsorted(articles[:,1],offset,side='right')
                require(j<len(articles) and articles[j,0]<=offset<articles[j,1],'unmapped PubMedQA token')
                result.update(pmid=int(articles[j,2]),source_locator='https://pubmed.ncbi.nlm.nih.gov/'+str(articles[j,2])+'/')
            joined = next((s for s in load(HERE/'example-receipt.json')['shards']
                           if ROOT/s['directory'] == directory), None)
            if joined:
                raw = ROOT/joined['source']
                require(sha(raw)==joined['sha256'], 'source example file changed')
                with raw.open() as f:
                    example = json.loads(next(islice(f,i,None)))
                result.update({k:example[k] for k in ('id','target_message_index','provenance','content_sha256') if k in example})
                result['messages'] = [
                    dict(index=j, role=m['role'], sha256=hashlib.sha256(compact(m).encode()).hexdigest())
                    for j,m in enumerate(example['messages'][:example['target_message_index']+1])]
                result['tools_sha256'] = hashlib.sha256(compact(example['tools']).encode()).hexdigest()
                result['source_locator'] = joined['source']+'#row='+str(i)
            return result
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    query = parser.add_mutually_exclusive_group(required=True)
    query.add_argument('--offset',type=int)
    query.add_argument('--source')
    parser.add_argument('--profile',default='opendfm16-candidate')
    parser.add_argument('--inventory',type=Path,default=HERE/'inventory')
    args = parser.parse_args()
    folder = args.inventory
    receipt = load(folder/'receipt.json')
    if args.profile not in receipt['totals']:
        parser.error('unknown profile')
    sources = {c['id']:c for c in records(folder/'components.jsonl.gz')}
    if args.offset is not None:
        if not 0 <= args.offset < receipt['tokens']:
            parser.error('offset outside backing')
        spans = [next(s for s in records(folder/'ranges.jsonl.gz') if s['start'] <= args.offset < s['end'])]
        keys = {spans[0]['component']}
    else:
        keys = {k for k,c in sources.items() if args.source.lower() in json.dumps([c['name'],c['repositories'],c['origins']]).lower()}
        spans = [s for s in records(folder/'ranges.jsonl.gz') if s['component'] in keys or any(p['component'] in keys for p in s.get('parts',[]))]
    keys.update(s['component'] for s in spans)
    groups = {s['decision_group'] for s in spans}
    keys.update(p['component'] for s in spans for p in s.get('parts',[]))
    decisions = [r for r in records(folder/(args.profile+'.jsonl.gz')) if r.get('record')=='decision' and r['component'] in groups]
    ids = {d for r in decisions for d in r['decisions']}
    result = dict(backing=receipt['backing'], evidence_revision=receipt['evidence_revision'], ranges=spans,
                  sources=[sources[k] for k in sorted(keys)], results=decisions,
                  findings=[f for f in records(folder/'decisions.jsonl.gz') if f['id'] in ids])
    if args.offset is not None:
        origin = sources[spans[0]['component']].get('origins')
        coverage = origin.get('publisher_message_coverage') if isinstance(origin,dict) else None
        result['example'] = source_example(spans[0],args.offset,coverage,receipt['evidence'])
        if spans[0]['locator'].startswith('SYNTH__'):
            from synth_wikipedia_lookup import historical_witnesses
            witnesses = historical_witnesses(spans[0], args.offset, receipt['backing'])
            if witnesses:
                result['synth_source_block'] = witnesses
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
