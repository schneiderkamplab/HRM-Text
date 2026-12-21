"""Local Set C throughput controller. Run from the campaign directory."""
import ast, collections, concurrent.futures, datetime, fcntl, json, os, re, shutil
import hashlib, subprocess, sys, time, traceback, urllib.request
from pathlib import Path
import pyarrow.parquet as pq

ROOT = Path.cwd().resolve()
OUT = ROOT / 'pipeline-monitor'
CFG = ROOT / 'generator-performance/cohorts.json'
PORTS = [18900,18901,18912,18914,18916,18905,18913]
STOP = OUT / 'pause'
PY = str(Path(Path('root55074.txt').read_text().strip())/'bin/python')
INTERVAL = 60

# These are concept prompts, never benchmark questions or answer keys.
TOPICS = {
    'moral disputes': 'moral luck|special obligations|supererogation|agent-relative permissions|consent under coercion|the nonidentity problem|demandingness|promissory obligations|collective responsibility|restitution|negative duties|fair allocation by lottery',
    'philosophy': 'counterfactual dependence|personal identity|epistemic closure|necessary and sufficient conditions|rigid designation|induction|mereology|validity and soundness|functionalism|externalism about meaning|moral realism|the distinction between use and mention',
    'professional psychology': 'alternate-form reliability|range restriction|measurement invariance|criterion contamination|interrater agreement|incremental validity|response bias|ecological validity|attrition bias|floor effects|practice effects|norm group selection',
    'high school psychology': 'proactive interference|partial reinforcement|latent learning|change blindness|source monitoring|perceptual constancy|habituation|stimulus generalization|social facilitation|working memory|spacing effects|signal detection',
    'prehistory': 'stratigraphic superposition|lithic refitting|seasonality evidence|relative dating|ceramic seriation|site formation processes|radiocarbon calibration|reuse of older materials|archaeological sampling bias|disturbed deposits|preservation bias|cross dating',
    'nutrition': 'energy density|food composition tables|nutrient retention|dry weight comparisons|dietary assessment bias|protein complementarity|serving size normalization|food moisture content|soluble and insoluble fiber|nutrient availability|added and intrinsic sugars|edible portion yield',
    'high school macroeconomics': 'real and nominal rates|labor force participation|automatic stabilizers|inventories in national accounts|net exports|GDP deflator|short run aggregate supply|potential output|exchange rate pass-through|real wage rigidity|money demand|gross and net investment',
    'elementary mathematics': 'composite area|remainders|timetable arithmetic|least common multiples|weighted mean|similar triangles|fractional changes|scale drawings|counting arrangements|elapsed time|integer constraints|perimeter and area',
    'high school mathematics': 'polynomial roots|inverse functions|conditional probability|arithmetic sequences|angle bisectors|coordinate transformations|exponential growth|modular arithmetic|piecewise functions|similar solids|domain restrictions|quadratic inequalities',
    'conceptual physics': 'torque balance|angular momentum|buoyancy|phase changes|wave interference|image formation|static friction|energy transfer|rotational inertia|relative motion|standing waves|pressure differences',
    'astronomy': 'stellar parallax|orbital inclination|apparent magnitude|angular resolution|synodic periods|eclipse geometry|stellar spectra|transit depth|seasonal sky visibility|lunar phases|light travel time|binary star motion',
}


TOPICS.update({
    'human aging': 'cohort versus age effects|selective attrition|period effects|housing accessibility|age structure diagrams|dependency ratios|survival curves|remaining life expectancy|retirement migration|intergenerational transfers|aging in place|household composition|demographic momentum|age standardization|life course transitions|longitudinal retest effects|support network composition|housing tenure|time use surveys|population replacement|survivorship bias|age heaping|life table interpretation|geographic sampling bias',
    'miscellaneous': 'map projections|musical intervals|negative space in prints|book collation|architectural load paths|weaving patterns|stage blocking|film continuity editing|orchestration|dictionary ordering|ceramic glazes|dance notation|museum provenance|typographic spacing|railway track gauges|weather chart symbols|camera perspective|contour maps|navigation bearings|linguistic register|instrument transposition|textile grain|print registration|verse meter|track event scoring|paper grain|library classification|architectural plan symbols|film frame rate|musical rests|pottery forming techniques|cartographic generalization',
})
EXTRA_TOPICS = {
    'elementary mathematics': 'minimum perimeter|missing digits|broken ruler measurements|nested containers|overlapping rectangles|balance puzzles|ticket bundles|mirror symmetry|fraction ordering|inventory reconciliation|mixed denominations|net folds|path counting|median under replacement|pattern position|painted cube faces',
    'high school psychology': 'source monitoring|context dependent recall|attentional blink|observational learning|retroactive interference|fundamental attribution error|fixed ratio schedules|perceptual set|binocular disparity|phonological loop|mere exposure|shaping|outgroup homogeneity|false consensus|encoding specificity|serial position effects',
    'moral disputes': 'compensatory justice|duties to future generations|moral standing of animals|paternalism|legitimate expectations|conflicts of interest|duties of confidentiality|fair allocation by lottery|restorative justice|procedural fairness|conscientious objection|informed refusal|fairness in public goods|collective action|role obligations|responsibility for omissions',
}
for subject, extra in EXTRA_TOPICS.items():
    TOPICS[subject]='|'.join(dict.fromkeys((TOPICS[subject]+'|'+extra).split('|')))


def diversify(source,base):
    line='     plan.append([i,s,t])'
    assert source.count(line)==1
    # Select a single discipline for miscellaneous questions. An independent
    # random discipline could conflict with the more specific concept below.
    source=re.sub(r"^     if s\['subject'\]=='miscellaneous':t\+=.*\n", "",source,flags=re.M)
    return 'TOPICS='+repr(TOPICS)+'\n'+source.replace(line, f"""     if domain in TOPICS:
      concepts=TOPICS[domain].split('|')
      random.Random(f'{{domain}}/{{i}}').shuffle(concepts)
      concept=concepts[({2*(base//1000-88)}+cycle)%len(concepts)]
      t+=f" Test {{concept}} through a concrete inference. Do not name the intended answer in the question. Use the concept to select a problem, never as a topic label in the stem."
      if domain in ('miscellaneous','elementary mathematics','high school mathematics','conceptual physics'):
       setting=random.Random(f'context/{{i}}/{base}/{{cycle}}').choice(['community archive','outdoor exhibit','restoration workshop','touring performance','small town library','historical collection','rural festival','competition judging','museum catalog','field notebook','temporary exhibition','community radio','editorial review','design studio','classroom demonstration','outdoor market'])
       t+=f" If natural, use a {{setting}} setting. Avoid standard textbook values such as 24 frames per second, ten-second clips and single-beat rests."
{line}""")


def put(path, data):
    tmp = path.with_suffix('.control.tmp')
    tmp.write_text(json.dumps(data,sort_keys=True))
    tmp.replace(path)


def load(path):
    return json.loads(Path(path).read_bytes())


def metrics(port):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/metrics',timeout=4) as f:
            text=f.read().decode()
        values={}
        for name in ['num_requests_running','num_requests_waiting','request_success_total','generation_tokens_total','num_preemptions_total']:
            matches=re.findall(r'^vllm:'+name+r'(?:\{.*?\})? ([0-9.eE+\-]+)',text,re.M)
            if matches:values[name]=sum(float(x) for x in matches)
        return values
    except Exception as exc:
        return {'error':str(exc)}


def tail(path):
    if not path.exists():return ''
    with path.open('rb') as src:
        src.seek(max(0,path.stat().st_size-4096))
        return src.read().decode(errors='replace').strip().split('\n')[-1][:160]


def publication():
    jobs={}
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():continue
        try:
            cmd=(p/'cmdline').read_bytes().replace(b'\0',b' ').decode(errors='replace').strip()
            if not re.search(r'(stage55053|parallel4050|set_c_publish|semantic(?:_round|_full|_triage|\d+)|summary_fixed_score|chunk_collision|coverage37|screen|watch\d+|continue\d+|set_c_generator_report)\.(py|sh)\b',cmd):continue
            if (p/'cwd').resolve()!=ROOT:continue
            info=dict(l.split(': ') for l in (p/'io').read_text().splitlines())
            stat=(p/'stat').read_text().rsplit(')',1)[1].split()
            jobs[p.name]=[cmd[:145],int(info['rchar']),int(info['wchar']),int(stat[11])+int(stat[12])]
        except (OSError,ValueError,KeyError):continue
    return jobs


def scan(cfg):
    counts=collections.Counter()
    manual=[]
    errors=[]
    inv=[]
    for base in cfg['mmlu']+[70000]:
        inv.append((base,20 if base==70000 else 30 if base>=71000 else 120,600))
    for base in cfg['pro']:
        p=Path(f'done{base}.txt')
        inv.append((base,int(p.read_text())-base if p.exists() and p.stat().st_size else 50,100))
    for base in cfg['arc']:inv.append((base,42,100))
    for base,width,delta in inv:
        for i in range(base,base+width):
            if base in cfg['arc'] and i%10>=2:continue
            if delta==600 and base!=70000 and Path(f'done{i}.json').exists():
                s=load(f'done{i}.json')
                counts['mmlu_attempts']+=s[0]
                counts['mmlu_drafts']+=s[1]
                if not Path(f'bank{i}.json').exists():counts['await_fit']+=s[1]
            for n in (i,i+delta):
                p=Path(f'bank{n}.json')
                if not p.exists():continue
                q=Path(f'queue{n}.json')
                if not q.exists():
                    counts['await_screen']+=len(load(p))
                    continue
                total=len(load(q))
                if not total:continue
                v=Path(f'consensus{n}.data')
                if not v.exists():
                    counts['await_models']+=total
                    continue
                a=[json.loads(l) for l in v.read_bytes().splitlines(True) if l.endswith(b'\n')]
                counts['await_models']+=total-len(a)
                counts['model_decisions']+=len(a)
                counts['repairs_requested']+=sum(x['status']=='rescreen' for x in a)
                if len(a)!=total:continue
                approved=sum(x['status']=='accepted' for x in a)
                if not approved:continue
                ans=Path(f'answers{n}.py')
                if not ans.exists() or not Path(f'holds{n}.json').exists():
                    counts['await_manual']+=approved
                    manual.append([n,approved])
                else:
                    counts['reviewed']+=approved
                    counts['manual_accept']+=len(ast.literal_eval(ans.read_text().split('=',1)[1]))
        for prefix in ('dispatch','supervise','pipeline','screens'):
            path=Path(f'{prefix}{base}.log')
            if not path.exists():continue
            for line in path.read_text().splitlines():
                if re.search(r' exit (?!0$)-?\d+$|^failed \[.+\]|^Traceback ',line):
                    match=re.search(r' (\d+) exit 1$',line) if prefix=='dispatch' else None
                    if match:
                        n=match[1]
                        receipt=OUT/f'rescreen-{n}.json'
                        if receipt.exists():
                            proof=load(receipt)
                            files=[Path(f'{k}{n}.{ext}') for k,ext in [('bank','json'),('near','log'),('cross','log'),('queue','json')]]
                            if proof.get('failure')==line and all(f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==proof['files'].get(f.name) for f in files):
                                continue
                    errors.append([str(path),line[:100]])
    if Path('solve65067.data').exists():
        for line in Path('solve65067.data').read_text().splitlines():
            counts['math_'+json.loads(line)['status']]+=1
        counts['math_await_manual']=counts['math_review']-sum(len(load(p)) for p in (Path(f'math_review{i}.json') for i in [65087,65088,65089]) if p.exists())
    return dict(counts),manual,errors


def launch(args,log):
    with open(log,'x') as out:
        p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,
                           start_new_session=True,env=dict(os.environ,OPENBLAS_NUM_THREADS='1',
                           OMP_NUM_THREADS='2',CUDA_VISIBLE_DEVICES=''))
    return p.pid

def review_client(source,early):
    """Keep the original validation and vary only a malformed response retry."""
    client=Path('consensus58344.py').read_text() if early else source
    start=client.index('async def ask(')
    end=client.index('class Cascade(',start)
    original=client[start:end]
    assert original.count("if attempt:raise ValueError('transport')")==1
    patched=original.replace('   o=await tr.post(b)', '''   reason='request'
   o=await tr.post(b)
   reason='model' ''').replace("   if c['finish_reason']", """   reason='finish'
   if c['finish_reason']""").replace("   if kind=='vote':return", """   reason='format'
   if kind=='vote':return""")
    patched=patched.replace("   if attempt:raise ValueError('transport')", """   code=(b['model'],kind,reason,attempt)
   _failed[code]+=1
   if _failed[code] in (1,10,50,100,500,1000):print('review_failure',*code,_failed[code],flush=True)
   if attempt:raise ValueError('transport')
   if reason=='format' and kind in ('vote','solve'):
    suffix=(' Output one word only in lowercase without punctuation or explanation.' if kind=='vote' else
            ' Use exactly two lines. First give one complete sentence explaining the solution. On the second line write only the single capital answer letter without punctuation or markup. If ambiguous or incomplete, return only INVALID.')
    first,*rest=b['messages']
    b=dict(b,messages=[dict(first,content=first['content']+suffix),*rest])""")
    patched="_failed=collections.Counter()\n"+patched
    if early:
        assert source.count('class Early(')==1
        return source.replace('class Early(',patched+'class Early(')
    return source[:start]+patched+source[end:]


SCREEN_WINDOW = """
def writer_pending():
 if not Path('ready4052.json').exists():return False
 # The prior proof owns a shared screen lease. Stop admitting readers as
 # soon as it exits so coverage and post-publication audits can drain them.
 import json
 try:
  report=json.loads(Path('pipeline-monitor/latest.json').read_bytes())
  for pid,entry in report['jobs'].items():
   if not pid.isdecimal() or not entry[0].endswith('/set_c_publish.py --proof'):continue
   p=Path('/proc')/pid
   if (p/'cwd').resolve()!=Path.cwd():continue
   if (p/'cmdline').read_bytes().rstrip(b'\\0').replace(b'\\0',b' ').decode()==entry[0]:return False
 except (OSError,ValueError,KeyError,TypeError):pass
 return True
"""

def prepare(base,cfg,weights):
    assert 72000<=base<=99000 and base%1000==0
    for i in range(base,base+30):
        for j in (i,i+600):
            for f in ('bank{}.json','chain{}.log','draft{}.data','plan{}.json','consensus{}.data','answers{}.py'):
                if Path(f.format(j)).exists():raise FileExistsError(f.format(j))
    slots=load('eligible71000.json')
    for b in cfg['mmlu']+[70000]:
        for n in range(b,b+(30 if b>=70000 else 120)):
            for j in (n,n+600):
                p=Path(f'answers{j}.py')
                if p.exists():
                    for slot in ast.literal_eval(p.read_text().split('=',1)[1]):
                        slots.pop(str(slot),None)
    for i in pq.read_table('screened-candidates.parquet',columns=['row'],filters=[('task','=','standard/MMLU')])['row'].to_pylist():
        slots.pop(str(i),None)
    if len(slots)<500:raise RuntimeError('Refresh task inventory before the next MMLU run')
    files={}
    for k in 'feed worker rolling dispatch revise cached supervise early prepare receipt launch view split'.split():
        name=k+'71000.'+('sh' if k=='launch' else 'py')
        s=Path(name).read_text().replace('71000',str(base)).replace('71030',str(base+30)).replace('71600',str(base+600))
        if k in ('cached','early'):
            s=review_client(s,k=='early')
        if k in ('worker','revise') and Path('near65476.py').exists() and Path('resolve65476.py').exists():
            src="Path('pipeline56256.py').read_text()"
            assert s.count(src)==1
            s=s.replace(src,src+".replace('near56256.py','near65476.py')")
        if k=='feed':
            s=diversify(s,base)
            s=s.replace('rows=slots[lane::5]',f'rows=[x for j,x in enumerate(slots) if {weights!r}[j%{len(weights)}]==lane]')
        if k=='launch':
            s=s.replace('==11906','=='+str(2*len(slots)))
        if k=='dispatch':
            # Let the staged lexical writer acquire screen.lock after existing
            # readers drain. Generation and consensus don't take that lock.
            assert s.count('if len(procs)>=4:')==1
            s=SCREEN_WINDOW+s.replace('if len(procs)>=4:',"if writer_pending() or len(procs)>=int(Path('pipeline-monitor/screen_limit').read_text()):")
        if k=='supervise':
            assert s.count("if not Path(f'revise{i}.log')")==1
            s=SCREEN_WINDOW+s.replace("if not Path(f'revise{i}.log')","if not writer_pending() and not Path(f'revise{i}.log')")
            s=s.replace('if len(procs)>=14:',"if len(procs)>=int(Path('pipeline-monitor/review_limit').read_text())+4:")
            s=s.replace('in procs)<10 and ready(n)',"in procs)<int(Path('pipeline-monitor/review_limit').read_text()) and ready(n)")
            s=s.replace(' time.sleep(5)',""" if not procs and all(Path(f'queue{i}.json').exists() or (Path(f'bank{i}.json').exists() and Path(f'bank{i}.json').read_text().strip()=='[]') for i in range(BASE,END)):
  if all(not ready(i) or (finished(i) and Path(f'revise{i}.log').exists() and (not ready(i+600) or finished(i+600))) for i in range(BASE,END)):break
 time.sleep(5)""".replace('BASE',str(base)).replace('END',str(base+30)))
        if k!='launch':compile(s,name,'exec')
        files[name.replace('71000',str(base))]=s
    files[f'eligible{base}.json']=json.dumps(slots)
    if any(Path(f).exists() for f in files):raise FileExistsError(base)
    for name,s in files.items():
        with open(name,'x') as out:out.write(s)
    if STOP.exists():raise RuntimeError('Paused')
    pid=launch(['bash',f'launch{base}.sh'],f'launch{base}.log')
    cfg['mmlu'].append(base)
    put(CFG,cfg)
    return dict(action='launch',base=base,attempts=2*len(slots),pid=pid,weights=weights)


def lane_weights(base,ports):
    # Use completed work per second. Bound the adjustment so every author
    # keeps getting trials even when a lane encounters a long timeout.
    weights=[]
    for lane,port in enumerate(PORTS[:5]):
        path=Path(f'rolling{base}-{lane}.log')
        lines=path.read_text().splitlines() if path.exists() else []
        stamps=[line[:24] for line in lines if re.match(r'^.{24} (start|done) ',line)]
        receipts=[Path(f'done{base+lane+i*5}.json') for i in range(6)]
        units=[5,5,2,2,2][lane]
        if len(stamps)==12 and all(p.exists() for p in receipts):
            elapsed=time.mktime(time.strptime(stamps[-1]))-time.mktime(time.strptime(stamps[0]))
            if elapsed>0:
                units=max(2,min(6,round(sum(load(p)[0] for p in receipts)/elapsed/4)))
        if ports[port].get('num_requests_waiting',0)>20:
            units=max(1,units-1)
        weights.extend([lane]*units)
    return weights


def decide(q,ports,available,previous=None,elapsed=0):
    healthy=all('num_requests_waiting' in v for v in ports.values())
    waiting=sum(v.get('num_requests_waiting',0) for v in ports.values())
    congested=waiting>350 or available<100 or not healthy
    # Matching and overlap screening are CPU-only. Keep them ahead of model
    # review during generation bursts, subject to memory and downstream limits.
    backlog=q.get('await_fit',0)+q.get('await_screen',0)
    drain=available<100 or not healthy or q.get('await_models',0)>=1800 or q.get('await_manual',0)>=450
    capacity=2 if drain else 8 if backlog>1000 else 4
    reviewers=4 if congested else 12 if q.get('await_models',0)>200 else 8
    starved=sum(ports[p].get('num_requests_waiting',0)==0 for p in PORTS[:5])>=3
    idle=sum(ports[p].get('num_requests_running',999)<10 and ports[p].get('num_requests_waiting',1)==0 for p in PORTS[:5])
    if idle>=2 and waiting<275 and q.get('await_models',0)<1000 and q.get('await_screen',0)<2000:
        starved=True
    # Allow one tick of lead time only while screens are actually draining
    # and model queues are low. Keep the hard cap during index refreshes.
    lead=0
    if previous and 45<=elapsed<=90 and q.get('await_models',0)<600 and waiting==0:
        drop=previous.get('await_screen',0)-q.get('await_screen',0)
        lead=min(1600,max(0,int(drop*60/elapsed)))
    # A new semantic bank can block screening for several minutes. Let a
    # single draft wave overlap the rebuild, with a tighter downstream cap.
    refresh=(any('prepared ' in tail(Path(name)) for name in
                 ('continue65468.log','continue101610.log','continue101657.log') if Path(name).is_file())
             and q.get('await_models',0)<150 and q.get('await_manual',0)<100
             and all(ports[p].get('num_requests_waiting',1)==0 for p in PORTS[:5])
             and sum(ports[p].get('num_requests_running',999)<10 for p in PORTS[:5])>=2)
    replenish=(not congested and starved and q.get('await_fit',0)<3500 and
               q.get('await_screen',0)<(8500 if refresh else 4000+lead) and q.get('await_models',0)<1800 and
               q.get('await_manual',0)<450)
    return capacity,reviewers,replenish

def tick():
    cfg=load(CFG)
    now=time.time()
    old=load(OUT/'latest.json') if (OUT/'latest.json').exists() else {}
    with concurrent.futures.ThreadPoolExecutor(7) as pool:
        ports=dict(zip(PORTS,pool.map(metrics,PORTS)))
    gpu=subprocess.check_output(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used','--format=csv,noheader,nounits'],text=True,timeout=10)
    queues,manual,errors=scan(cfg)
    from report179 import complete
    f,p=next(complete())
    published=pq.ParquetFile(p).metadata.num_rows
    jobs=publication()
    available=int(re.search(r'MemAvailable:\s+(\d+)',Path('/proc/meminfo').read_text())[1])/1048576
    screens,reviews,refill=decide(queues,ports,available,old.get('queues'),now-old.get('epoch',now))
    notices=[]
    actions=[]
    if queues.get('math_await_manual',0):notices.append('math review required')
    if manual:notices.append('manual review required')
    if errors:notices.append('inspect failed workers')
    if now-f.stat().st_mtime>3600:notices.append('no new manifest in an hour')
    if not any('set_c_generator_report' in v[0] for v in jobs.values()) and not STOP.exists():
        actions.append(dict(action='restart report',pid=launch([PY,'-I','-Bu','direct57342.py','../../../../scripts/set_c_generator_report.py','--interval','300'],OUT/f'report-{int(now)}.log')))
    if not STOP.exists() and published<500354:
        for key,value in [('screen_limit',screens),('review_limit',reviews)]:
            if not (OUT/key).exists() or load(OUT/key)!=value:
                put(OUT/key,value)
                actions.append(dict(action=key,value=value))
        last=max(cfg['mmlu'])
        active=sum(not Path(f'done{n}.json').exists() for n in range(last,last+30))
        if refill and not active and now-Path(f'launch{last}.log').stat().st_mtime>240 and not errors and published<500354 and last<99000 and shutil.disk_usage('/var/tmp').free>40*2**30:
            weights=lane_weights(last,ports)
            actions.append(prepare(last+1000,cfg,weights))
        elif active:notices.append(f'{active} draft waves unfinished')
    stalls={}
    for pid,v in jobs.items():
        if old.get('jobs',{}).get(pid)==v:
            stalls[pid]=old.get('stalls',{}).get(pid,0)+round(now-old['epoch'])
            if stalls[pid]>=300 and any(t in v[0] for t in ('stage55053','parallel4050','set_c_publish','coverage37','semantic_full','semantic_triage','summary_fixed_score','chunk_collision')):
                notices.append('publication worker without CPU or I/O progress for five minutes '+pid)
    joint={}
    for tag in cfg['mmlu_joint']:
        path=Path(f'cross{tag}.log')
        if path.exists():joint[tag]=tail(path)
    report=dict(stalls=stalls,joint=joint,time=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),epoch=now,
                gpu=gpu.splitlines(),ports=ports,queues=queues,manual=manual,errors=errors[-12:],
                jobs=jobs,actions=actions,notices=notices,paused=STOP.exists(),published=published,
                manifest=f.parent.parent.name,manifest_age_s=round(now-f.stat().st_mtime),
                net_since_previous=published-old.get('published',published),
                logs={name:tail(Path(name)) for name in ['continue65284.log','stage-after-119.log','continue65468.log','stage-after-120.log','continue101610.log','report65090.log']})
    # Keep a bounded series of counters across controller restarts. Publication
    # is bursty, so distinguish five-minute movement from hourly net growth.
    series=OUT/'rates.json'
    points=load(series) if series.exists() else []
    point={k:queues.get(k,0) for k in ('mmlu_attempts','model_decisions','reviewed','manual_accept','await_screen','await_manual')}
    point.update(epoch=now,published=published)
    points=[p for p in points if now-3700<=p['epoch']<now]+[point]
    for window in (300,3600):
        start=min(points,key=lambda p:abs(now-p['epoch']-window))
        if abs(now-start['epoch']-window)<=75:
            diff={k:round(v-start[k]) for k,v in point.items()}
            diff['seconds']=diff.pop('epoch')
            report[f'delta_{window}s']=diff
            if window==300 and queues.get('await_models',0) and not diff['model_decisions']:
                notices.append('model queue pending without decisions for about five minutes')
    put(series,points)
    put(OUT/'latest.json',report)
    with (OUT/'history.jsonl').open('a') as out:print(json.dumps(report),file=out)
    print(report['time'],queues,actions,notices,flush=True)


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    with (OUT/'controller.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        put(OUT/'pid',os.getpid())
        while not (OUT/'stop').exists():
            started=time.monotonic()
            try:tick()
            except Exception:
                traceback.print_exc()
            while True:
                try:
                    if os.waitpid(-1,os.WNOHANG)[0]==0:break
                except ChildProcessError:break
            time.sleep(max(1,INTERVAL-(time.monotonic()-started)))
