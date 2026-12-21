"""Verify original article attribution links for WikiBio empty-field targets."""
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
import zipfile

import orjson

from build import HERE,require,sha
from miromind_query_origins import read


def main():
    source = 'wikibio-empty-fields.json.gz'
    native = read(source)
    wanted = defaultdict(dict)
    for r in native['examples']:
        match, = r['matches']
        split,i,page,title,fields,mode,length = match
        require(not fields,'nonempty original infobox')
        if i in wanted[split]:
            require(wanted[split][i]==(page,title),'conflicting native page')
        wanted[split][i] = page,title
    archive = Path('/var/tmp/dfm16-wikibio-source.zip')
    require(sha(archive)==native['archive_sha256'],'original archive changed')
    credits = []
    with zipfile.ZipFile(archive) as z:
        for split,rows in wanted.items():
            base = f'wikipedia-biography-dataset/{split}/{split}.'
            with ExitStack() as stack:
                streams = [stack.enter_context(z.open(base+key)) for key in ('id','title','url','contributors')]
                for i,(ident,title,url,history) in enumerate(zip(*streams,strict=True)):
                    if i not in rows:
                        continue
                    page,expected = rows[i]
                    site = url.decode().strip()
                    contributors = history.decode().strip()
                    require(int(ident)==page and title.decode().strip()==expected and site.endswith('curid='+str(page)) and
                            contributors==site+'&action=history','publisher attribution changed')
                    credits.append(dict(split=split,row=i,page_id=page,title=expected,article=site,contributors=contributors))
    require(len(credits)==sum(map(len,wanted.values())),'missing credit')
    result = dict(source_sha256=sha(HERE/source),archive_sha256=native['archive_sha256'],credits=credits)
    (HERE/'wikibio-empty-credits.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2|orjson.OPT_APPEND_NEWLINE))
    print(len(credits))


if __name__=='__main__':
    main()
