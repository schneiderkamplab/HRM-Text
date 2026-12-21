"""Find complete held-out coding evaluation prompts in UltraData answers and reasoning."""
from collections import defaultdict

from build import HERE, sha
from ultradata_coding_evaluation import reference_fields
from ultradata_coding_response_overlap import write_overlap


def main():
    originals,counts = reference_fields()
    groups = defaultdict(list)
    for (repo,path),questions in originals.items():
        for i,q in enumerate(questions):
            groups[q].append([repo,path,i])
    write_overlap(groups,HERE/'ultradata-coding-evaluation-responses.json.gz',
                  dict(editions_sha256=sha(HERE/'coding-evaluation-editions.json'),
                       originals_sha256=sha(HERE/'code-original-editions.json'),reference_rows=counts))


if __name__=='__main__':
    main()
