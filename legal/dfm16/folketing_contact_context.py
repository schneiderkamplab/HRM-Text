"""Classify mailbox syntax and measure separate review groups without retaining addresses."""
from collections import Counter
import gzip

import numpy as np
import orjson
from tokenizers import Tokenizer

from build import BACK, HERE, load, require, sha
from folketing_contact_check import EMAIL


# These exact mailbox names explicitly describe an office or function.
FUNCTIONS = {'post','postkasse','postmodtagelse','hovedpostkasse','info','information','kontakt',
             'sekretariat','presse','press','redaktion','reception','administration','support',
             'kundeservice','service','webmaster','mail','office','enquiries','inquiries','privacy','dpo'}


def main():
    source = HERE/'folketing-contact-origins.json.gz'
    native = orjson.loads(gzip.open(source).read())
    backing = np.load(BACK/'tokens.npy',mmap_mode='r')
    tok = Tokenizer.from_file(load(BACK/'metadata.json')['tokenizer_info']['tokenizer_path'])
    tld_file = HERE/"iana-tlds.txt"
    lines = tld_file.read_text().splitlines()
    require(lines[0].startswith("# Version ") and "DK" in lines,"invalid IANA snapshot")
    tlds = set(lines[1:])
    shape = Counter()
    counts = Counter()
    unique = {}
    ranges = []
    grouped = Counter()
    for r in native['ranges']:
        lo,hi = r['start'],r['end']
        text = tok.decode(backing[lo:hi].tolist(),skip_special_tokens=False).encode()
        kinds = []
        for a,b,role,docs in r['refs']:
            value = text[a:b]
            require(EMAIL.fullmatch(value) is not None,'span changed')
            local,domain = value.lower().decode('ascii').split('@')
            in_root = domain.rsplit('.',1)[-1].upper() in tlds
            nearby_marker = b'[email]' in (text[max(0,a-100):a]+b' '+text[b:b+100]).lower()
            shape['listed_tld' if in_root else 'unlisted_tld']+=1
            shape['email_marker_within_100_bytes']+=nearby_marker
            if domain in {'example.org','example.com','example.net','example.invalid'}:
                kind = 'reserved_example_domain'
            elif local in FUNCTIONS:
                kind = 'explicit_function_name'
            else:
                kind = 'other_local_part'
            unique.setdefault(kind,set()).add(value.lower())
            counts[kind]+=1
            kinds.append(kind)
        group = '+'.join(sorted(set(kinds)))
        grouped[group]+=1
        ranges.append(dict(start=lo,end=hi,group=group,kinds=kinds))
    out = dict(origins_sha256=sha(source),backing=native['backing'],explicit_function_names=sorted(FUNCTIONS),
               iana_url="https://data.iana.org/TLD/tlds-alpha-by-domain.txt",iana_sha256=sha(tld_file),iana_version=lines[0],shape=shape,
               matches=counts,case_insensitive_values={k:len(v) for k,v in unique.items()},examples=grouped,ranges=ranges)
    with (HERE/'folketing-contact-context.json.gz').open('wb') as raw:
        with gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as f:
            f.write(orjson.dumps(out))
    print(counts,grouped,out['case_insensitive_values'],shape)


if __name__ == '__main__':
    main()
