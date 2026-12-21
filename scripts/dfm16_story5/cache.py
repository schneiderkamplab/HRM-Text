"""Pin final training arrays locally. Restore via links without source processing."""

import argparse
import hashlib
import os
import shutil
from pathlib import Path

from .build import OUT, read, write

CACHE = Path("data/dfm16/rebuild-story5-v1")
MANIFEST = CACHE / "manifest.json"


def digest(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def snapshot():
    CACHE.mkdir(exist_ok=True)
    assert not MANIFEST.exists()
    meta = read(OUT / "metadata.json")
    assert (
        meta["training_ready"]
        and digest(OUT / "validated.json") == meta["qualification_sha256"]
    )
    files = {}

    def save(p, k):
        dest = CACHE / k
        dest.parent.mkdir(parents=True, exist_ok=True)
        if k == "tokens.base.npy":
            if not dest.exists():
                os.link(p.resolve(), dest)
            assert dest.samefile(p)
        else:
            shutil.copyfile(p, dest)
            assert digest(p) == digest(dest)
        s = dest.stat()
        files[k] = [
            s.st_size,
            s.st_mtime_ns,
            None if k == "tokens.base.npy" else digest(dest),
        ]

    for p in OUT.iterdir():
        if p.is_dir():
            for f in p.iterdir():
                save(f, str(f.relative_to(OUT)))
        else:
            save(p, p.name)
    save(Path(meta["tokenizer_info"]["tokenizer_path"]), "tokenizer.json")
    write(MANIFEST, files)


def restore(dst):
    files = read(MANIFEST)
    for k, (size, mtime, sha) in files.items():
        p = CACHE / k
        st = p.stat()
        if st.st_size != size or st.st_mtime_ns != mtime:
            raise ValueError(k)
    dst.mkdir(parents=True)
    for k in files:
        if k == "metadata.json":
            continue
        p = dst / k
        p.parent.mkdir(exist_ok=True)
        p.symlink_to((CACHE / k).absolute())
    meta = read(CACHE / "metadata.json")
    meta["tokenizer_info"].update(
        tokenizer_path=str((dst / "tokenizer.json").absolute()),
        chat_template_path=str((dst / "chat_template.jinja").absolute()),
    )
    write(dst / "metadata.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", type=Path)
    args = parser.parse_args()
    if args.destination:
        restore(args.destination)
    else:
        snapshot()
