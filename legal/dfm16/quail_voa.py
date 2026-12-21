"""Compare QuAIL news passages and bylines with their credited VOA articles."""
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

from lxml import html
import requests

from build import HERE, load, require, sha


def main(checkout):
    source = load(HERE/'quail-source.json')
    passages = []
    for name, metadata in source['archives'].items():
        path = checkout/name
        require(sha(path)==metadata['sha256'], 'QuAIL archive digest mismatch')
        for node in ET.parse(path).findall("./text[@domain='news']"):
            passages.append((node.get('id'), node.findtext('metadata/url').strip(),
                             node.findtext('metadata/author').strip(), ' '.join(node.findtext('text_body').split())))

    def compare(row):
        context_id, url, author, passage = row
        record = dict(context_id=context_id, credited_url=url)
        try:
            response = requests.get(url.replace('.com//','.com/'),timeout=30)
            record.update(status=response.status_code, resolved_url=response.url)
            if response.ok:
                tree = html.fromstring(response.content)
                paras = tree.xpath("//*[contains(concat(' ',normalize-space(@class),' '),' wsw ')]//p")
                text = ' '.join(' '.join(p.text_content() for p in paras).split())
                record.update(article_text_sha256=sha256(text.encode()).hexdigest(),
                              bylines=tree.xpath("//meta[translate(@name,'A','a')='author']/@content"),
                              exact_passage=passage in text,
                              wire_mentions=sorted(set(re.findall(r'\b(?:Reuters|Associated Press|Agence France.Presse|AFP)\b',text))))
                words = re.findall(r'\w+',passage.casefold())
                article_words = re.findall(r'\w+',text.casefold())
                blocks = SequenceMatcher(None,words,article_words,autojunk=False).get_matching_blocks()
                record.update(passage_words=len(words), longest_contiguous_words=max(b.size for b in blocks),
                              ordered_matching_words=sum(b.size for b in blocks))
                record['publisher_byline_matches'] = author in record['bylines']
        except requests.RequestException as error:
            record['error'] = type(error).__name__
        return record

    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(compare,passages))
    require(len(rows)==170 and len({r['context_id'] for r in rows})==170,'missing news passages')
    (HERE/'quail-voa-articles.json').write_text(json.dumps(dict(source_sha256=sha(HERE/'quail-source.json'),
                                                                articles=rows),indent=2)+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]))
