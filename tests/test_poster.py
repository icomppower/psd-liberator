import json
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from psd_liberator.core import convert, write_folder, write_ora

ROOT = Path(__file__).resolve().parents[1]
PSD = ROOT / "examples" / "poster.psd"


def setup_module():
    if not PSD.exists():
        subprocess.run([sys.executable, str(ROOT / "examples" / "make_demo.py")], check=True)


def test_ora_structure(tmp_path):
    res = convert(PSD)
    out = tmp_path / "poster.ora"
    write_ora(res, out)
    z = zipfile.ZipFile(out)
    first = z.infolist()[0]
    assert first.filename == "mimetype"
    assert first.compress_type == zipfile.ZIP_STORED
    assert z.read("mimetype") == b"image/openraster"
    root = ET.fromstring(z.read("stack.xml"))
    assert (root.get("w"), root.get("h")) == ("1200", "1600")
    top = list(root.find("stack"))
    # top-most first
    assert top[0].get("name") == "Draft notes"
    assert top[0].get("visibility") == "hidden"
    assert top[-1].get("name") == "Background"
    sky = next(e for e in root.iter("layer") if e.get("name") == "Skyline")
    assert sky.get("composite-op") == "svg:multiply"
    assert (sky.get("x"), sky.get("y")) == ("0", "1000")
    glow = next(e for e in root.iter("layer") if e.get("name") == "Glow")
    assert abs(float(glow.get("opacity")) - 160 / 255) < 0.01
    for e in root.iter("layer"):
        assert e.get("src") in z.namelist()


def test_folder_and_manifest(tmp_path):
    res = convert(PSD)
    write_folder(res, tmp_path / "layers")
    m = json.loads((tmp_path / "layers" / "manifest.json").read_text())
    names = [n["name"] for n in m["layers"]]
    assert names == ["Draft notes", "Tagline", "Title", "Skyline", "Sun", "Background"]
    sun = m["layers"][4]
    assert [c["name"] for c in sun["children"]] == ["Sun disc", "Glow"]
    assert (tmp_path / "layers" / "merged.png").exists()
    assert len(list((tmp_path / "layers").glob("0*.png"))) == 7
