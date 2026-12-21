"""Pin Hunspell and language dictionaries locally, without system installation."""

import hashlib
import io
import json
import subprocess
import tarfile
from concurrent.futures import ThreadPoolExecutor

import httpx

from scripts.dfm16_pairs.controls import pairs
from scripts.dfm16_validation.blind import OUT

DIR = OUT / "lexicons"


def fetch(url, sha, algorithm="sha256"):
    b = httpx.get(url, timeout=60, follow_redirects=True).raise_for_status().content
    if hashlib.new(algorithm, b).hexdigest() != sha:
        raise ValueError(url)
    return b


def get(lang):
    code = {"pt_pt": "pt-pt", "en": "en", "nb": "nb"}.get(lang, lang)
    pin = DIR / (lang + ".json")
    if not pin.exists():
        r = httpx.get(
            "https://registry.npmjs.org/dictionary-" + code + "/latest", timeout=30
        )
        if r.status_code == 404:
            return
        m = r.raise_for_status().json()
        pin.write_text(
            json.dumps({k: m.get(k) for k in ["name", "version", "license", "dist"]})
        )
    d = json.loads(pin.read_text())["dist"]
    blob = fetch(d["tarball"], d["shasum"], "sha1")
    with tarfile.open(fileobj=io.BytesIO(blob)) as t:
        for ext in ["aff", "dic"]:
            (DIR / f"{lang}.{ext}").write_bytes(
                t.extractfile("package/index." + ext).read()
            )
        for member in t:
            if "license" in member.name.lower() and member.isfile():
                (DIR / (lang + ".license")).write_bytes(t.extractfile(member).read())
    print(lang, flush=True)


if __name__ == "__main__":
    DIR.mkdir(exist_ok=True, parents=True)
    file = DIR / "lib.deb"
    file.write_bytes(
        fetch(
            "https://archive.ubuntu.com/ubuntu/pool/main/h/hunspell/libhunspell-1.7-0_1.7.2+really1.7.2-10build3_amd64.deb",
            "77849069ed487a16c1dcf71122cc9578f6610542e52a85fc259aa0932a13da22",
        )
    )
    subprocess.run(["dpkg-deb", "-x", file, DIR], check=True)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(get, [lang for _, lang, _, _ in pairs()]))
