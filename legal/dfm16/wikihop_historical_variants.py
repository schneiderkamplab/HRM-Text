"""Check unresolved historical passages for paragraph boundaries, typography and normalized word matches."""
from collections import Counter
import gzip
from pathlib import Path
import re
import sys
import unicodedata

from lxml import html
import orjson
import pyarrow.parquet as pq

from build import HERE,load,require,sha
from wikihop_passage_titles import key


def typography(s):
    return ' '.join(unicodedata.normalize('NFKC',s).translate(str.maketrans({'’':"'",'‘':"'",'“':'"','”':'"','–':'-','—':'-'})).split())


def words(s):
    return ' '.join(re.findall(r'\w+',typography(s).casefold()))


def main(name,cache):
    source_file = HERE/name
    source = load(source_file)
    needed = {h for record in source['titles'] for h in record['passages']}
    archive = Path('/var/tmp/dfm16-wikihop/train.parquet')
    require(sha(archive)==source['source_sha256'],'WikiHop source differs')
    passages = {}
    for batch in pq.ParquetFile(archive).iter_batches(columns=['supports']):
        for docs in batch.column(0).to_pylist():
            for doc in docs:
                h = key(doc).hex()
                if h in needed:
                    passages[h]=' '.join(doc.split())
    rows = []
    kinds = Counter()
    for record in source['titles']:
        if 'oldid' not in record:
            for h in record['passages']:
                rows.append(dict(h=h,title=record['title'],kind='no_revision'))
                kinds['no_revision']+=1
            continue
        path = cache/(str(record['oldid'])+'-parse.json')
        require(sha(path)==record['render_sha256'],'cached revision differs')
        tree = html.fromstring(load(path)['parse']['text']['*'])
        for ref in tree.xpath('//sup[contains(@class,"reference")]'):
            ref.drop_tree()
        body = ' '.join(' '.join(p.text_content() for p in tree.xpath('//p')).split())
        canonical = typography(body)
        tokens = ' '+words(body)+' '
        for h in record['passages']:
            text = passages[h]
            if record['exact_locations'][h]:
                kind = 'exact_paragraph'
            elif text in body:
                kind = 'exact_across_paragraphs'
            elif typography(text) in canonical:
                kind = 'complete_after_typographic_normalization'
            elif ' '+words(text)+' ' in tokens:
                kind = 'complete_casefolded_word_sequence'
            else:
                kind = 'unresolved'
            rows.append(dict(h=h,title=record['title'],oldid=record['oldid'],kind=kind))
            kinds[kind]+=1
    out = dict(source_sha256=sha(source_file),counts=kinds,rows=rows)
    dest = HERE/(source_file.stem+'-variant-check.json')
    dest.write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2)+b'\n')
    print(kinds)


if __name__ == '__main__':
    main(sys.argv[1],Path(sys.argv[2]))
