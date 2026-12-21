"""Locate confirmed distilled-only AM-Thinking query matches in the token backing."""
from build import HERE
from logics_query_ranges import write_ranges
from miromind_query_origins import read
from ultradata_am_thinking import LABEL


if __name__=='__main__':
    source = 'ultradata-am-thinking.json.gz'
    native = read(source)
    inputs = []
    for shard in native['shards']:
        labels = []
        for i,refs in shard['matches']:
            editions = {native['groups'][g][0] for g,row in refs}
            group = 'matched' if editions=={'a-m-team/AM-Thinking-v1-Distilled'} else '+'.join(sorted(editions)) or 'unmatched'
            labels.append((i,group))
        inputs.append((shard['directory'],labels))
    write_ranges(inputs,source,'am-thinking-editions.json',LABEL,50775159,HERE/'am-query-ranges.json.gz')
