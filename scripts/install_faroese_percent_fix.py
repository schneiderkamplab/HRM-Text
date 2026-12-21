"""Install versioned Faroese Divvun pipelines alongside the pinned upstream assets."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path("/work/dfm/tools/divvun")
BUNDLE = ROOT / "grammar-fao_1.0.0+build.48_noarch-all.zcheck"
SOURCE = Path(__file__).resolve().parents[1] / "post_training/faroese/rules/attached-percent.cg3"


def patched_spec(xml):
    root = ET.fromstring(xml)
    count = 0
    for pipeline in root.findall("pipeline"):
        splitter = pipeline.find("mwesplit")
        if splitter is not None:
            rule = ET.fromstring('<cg><grammar n="attached-percent.bin"/></cg>')
            pipeline.insert(list(pipeline).index(splitter), rule)
            count += 1
    if not count:
        raise ValueError("No Faroese multiword split stages found")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def install():
    destination = ROOT / "fo-attached-percent-v2"
    if destination.exists():
        raise FileExistsError(destination)
    lib = ROOT / "runtime/usr/lib"
    env = dict(os.environ, LD_LIBRARY_PATH=os.pathsep.join(map(str, (lib, lib / "x86_64-linux-gnu"))))
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        stage = Path(temp) / destination.name
        stage.mkdir()
        rule = stage / "attached-percent.bin"
        subprocess.run([ROOT / "runtime/usr/bin/cg-comp", SOURCE, rule], env=env, check=True)
        shutil.copyfile(SOURCE, stage / SOURCE.name)
        derived = ROOT / "local-fo-v2"
        for resource in derived.iterdir():
            if resource.name != "pipespec.xml":
                (stage / resource.name).symlink_to(resource)
        (stage / "pipespec.xml").write_bytes(patched_spec((derived / "pipespec.xml").read_bytes()))
        with zipfile.ZipFile(BUNDLE) as original, zipfile.ZipFile(stage / "grammar-fao.zcheck", "w") as archive:
            for name in original.namelist():
                if name == "pipespec.xml":
                    archive.writestr(name, patched_spec(original.read(name)))
                else:
                    with original.open(name) as src, archive.open(name, "w") as dst:
                        shutil.copyfileobj(src, dst, length=1024 * 1024)
            archive.write(rule, rule.name)
        stage.rename(destination)


if __name__ == "__main__":
    install()
