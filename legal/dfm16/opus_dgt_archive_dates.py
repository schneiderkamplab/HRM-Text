"""Verify retained DGT volumes against the dated JRC archive objects."""
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import sys

import orjson
import requests

from build import HERE, load, require, sha


def main(cache):
    root='https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/DGT-TM/Resources/DGT-TM-2014/'
    page=requests.get(root,timeout=30)
    page.raise_for_status()
    catalogue=load(HERE/'opus-dgt-commission-distributions.json')['volumes']
    def verify(item):
        url,dist=item
        local=cache/('-'.join(url.split('/')[-2:]))
        name=local.name.split('2014-',1)[1]
        line,=[l for l in page.text.splitlines() if 'href="'+name+'"' in l]
        date=re.search(r'(2014-\d\d-\d\d) (\d\d:\d\d)',line)
        require(date is not None,'missing historical modification date')
        h=hashlib.sha256()
        with requests.get(root+name,stream=True,timeout=60) as response:
            response.raise_for_status()
            modified=response.headers['Last-Modified']
            for block in response.iter_content(2**20):
                h.update(block)
        require(h.hexdigest()==sha(local),'JRC servers differ')
        from email.utils import parsedate_to_datetime
        require(parsedate_to_datetime(modified).date().isoformat()==date[1],'listing and HTTP modification dates differ')
        return url,dict(archive_url=root+name,archive_last_modified=modified,listing_date=date[1],sha256=h.hexdigest(),
                        catalogue_issued=dist[0]['issued'],catalogue_modified=dist[0]['modified'])
    with ThreadPoolExecutor(max_workers=4) as pool:
        volumes=dict(pool.map(verify,[(k,v) for k,v in catalogue.items() if '/DGT-TM-2014/' in k]))
    require(len(volumes)==7,'2014 distribution list incomplete')
    out=dict(archive=root,listing_sha256=hashlib.sha256(page.content).hexdigest(),volumes=volumes)
    (HERE/'opus-dgt-2014-archive-dates.json').write_bytes(orjson.dumps(out,option=orjson.OPT_INDENT_2))
    print([(k.split('/')[-1],v['listing_date']) for k,v in volumes.items()])


if __name__=='__main__':
    main(Path(sys.argv[1]))
