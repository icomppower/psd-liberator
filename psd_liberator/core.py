"""Convert a PSD into OpenRaster (.ora), per-layer PNGs and a JSON manifest."""

from __future__ import annotations

import io
import json
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image
from psd_tools import PSDImage

# PSD blend mode name -> OpenRaster composite-op
BLEND_MAP = {
    "NORMAL": "svg:src-over",
    "PASS_THROUGH": "svg:src-over",
    "MULTIPLY": "svg:multiply",
    "SCREEN": "svg:screen",
    "OVERLAY": "svg:overlay",
    "DARKEN": "svg:darken",
    "LIGHTEN": "svg:lighten",
    "COLOR_DODGE": "svg:color-dodge",
    "COLOR_BURN": "svg:color-burn",
    "HARD_LIGHT": "svg:hard-light",
    "SOFT_LIGHT": "svg:soft-light",
    "DIFFERENCE": "svg:difference",
    "EXCLUSION": "svg:exclusion",
    "COLOR": "svg:color",
    "LUMINOSITY": "svg:luminosity",
    "HUE": "svg:hue",
    "SATURATION": "svg:saturation",
    "LINEAR_DODGE": "svg:plus",
}


RASTER_KINDS = {
    "pixel", "type", "shape", "smartobject",
    "solidcolorfill", "gradientfill", "patternfill",
    "group", "artboard",
}


@dataclass
class Result:
    source: str
    width: int
    height: int
    layers: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    files: dict = field(default_factory=dict)  # archive path -> PNG bytes
    stats: dict = field(default_factory=lambda: {"layers": 0, "groups": 0, "text": 0, "rasterized": 0, "skipped": 0})


def _slug(name: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").lower()
    return s[:40] or "layer"


def _blend(layer, res: Result) -> tuple[str, str]:
    name = getattr(layer.blend_mode, "name", str(layer.blend_mode)).upper()
    op = BLEND_MAP.get(name)
    if op is None:
        res.warnings.append(f"'{layer.name}': blend mode {name.lower()} has no OpenRaster equivalent, using normal")
        op = "svg:src-over"
    return name.lower(), op


def _png(img: Image.Image) -> bytes:
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=False)
    return buf.getvalue()


def _rasterize(layer, res: Result):
    """Return (PIL image, left, top) for a non-group layer, or None."""
    kind = layer.kind
    img = None
    left, top = layer.left, layer.top
    # Pixel layers without masks/effects: raw pixels are exact.
    if kind == "pixel" and not layer.has_mask() and not layer.has_effects():
        try:
            img = layer.topil()
        except Exception:
            img = None
    if img is None:
        try:
            # composite() bakes in layer opacity; render at full opacity and
            # carry opacity as metadata so it isn't applied twice.
            saved = layer.opacity
            try:
                layer.opacity = 255
                img = layer.composite()
            finally:
                layer.opacity = saved
            if kind != "pixel":
                res.stats["rasterized"] += 1
            bbox = layer.bbox
            left, top = bbox[0], bbox[1]
        except Exception as e:  # noqa: BLE001
            res.warnings.append(f"'{layer.name}' ({kind}): could not rasterize ({e.__class__.__name__}), skipped")
            res.stats["skipped"] += 1
            return None
    if img is None or img.width == 0 or img.height == 0:
        res.warnings.append(f"'{layer.name}' ({kind}): empty layer, skipped")
        res.stats["skipped"] += 1
        return None
    return img, left, top


def _walk(container, res: Result, counter: list) -> list:
    """Walk layers top-most first; return manifest nodes."""
    nodes = []
    for layer in reversed(list(container)):  # psd-tools is bottom-up; ORA is top-down
        blend_name, op = _blend(layer, res)
        base = {
            "name": layer.name,
            "kind": layer.kind,
            "visible": bool(layer.visible),
            "opacity": round(layer.opacity / 255, 4),
            "blend": blend_name,
            "composite_op": op,
            "clipped": bool(getattr(layer, "clipping_layer", False)),
        }
        if base["clipped"]:
            res.warnings.append(f"'{layer.name}': clipping mask flattened to a normal layer")
        if layer.kind not in RASTER_KINDS and not layer.is_group():
            # Adjustment layers (levels, curves, ...) modify what's below; there is no
            # pixel equivalent in OpenRaster. Keep them in the manifest, not the stack.
            base["manifest_only"] = True
            res.warnings.append(f"'{layer.name}': {layer.kind} adjustment layer has no open equivalent; recorded in manifest only")
            nodes.append(base)
            continue
        if layer.is_group():
            res.stats["groups"] += 1
            base["isolated"] = blend_name != "pass_through"
            base["children"] = _walk(layer, res, counter)
            nodes.append(base)
            continue
        r = _rasterize(layer, res)
        if r is None:
            continue
        img, left, top = r
        counter[0] += 1
        fname = f"{counter[0]:04d}_{_slug(layer.name)}.png"
        res.files[f"data/{fname}"] = _png(img)
        res.stats["layers"] += 1
        base.update({"file": fname, "x": int(left), "y": int(top), "w": img.width, "h": img.height})
        if layer.kind == "type":
            res.stats["text"] += 1
            try:
                base["text"] = layer.text
            except Exception:  # noqa: BLE001
                pass
            try:
                fonts = layer.resource_dict["FontSet"]
                base["fonts"] = sorted({str(f["Name"]).strip("'\"") for f in fonts})
            except Exception:  # noqa: BLE001
                pass
        nodes.append(base)
    return nodes


def convert(path: str | Path) -> Result:
    path = Path(path)
    psd = PSDImage.open(path)
    res = Result(source=path.name, width=psd.width, height=psd.height)
    res.layers = _walk(psd, res, [0])
    try:
        merged = psd.composite()
    except Exception:  # noqa: BLE001
        merged = None
    if merged is None:
        merged = Image.new("RGBA", (psd.width, psd.height))
        res.warnings.append("could not build merged preview")
    res.files["mergedimage.png"] = _png(merged)
    thumb = merged.copy()
    thumb.thumbnail((256, 256))
    res.files["Thumbnails/thumbnail.png"] = _png(thumb)
    return res


def _stack_xml(nodes: list, parent: ET.Element) -> None:
    for n in nodes:
        if n.get("manifest_only"):
            continue
        common = {
            "name": n["name"],
            "visibility": "visible" if n["visible"] else "hidden",
            "opacity": f"{n['opacity']:.4f}",
            "composite-op": n["composite_op"],
        }
        if "children" in n:
            el = ET.SubElement(parent, "stack", common)
            el.set("isolation", "isolate" if n.get("isolated") else "auto")
            _stack_xml(n["children"], el)
        else:
            el = ET.SubElement(parent, "layer", common)
            el.set("src", f"data/{n['file']}")
            el.set("x", str(n["x"]))
            el.set("y", str(n["y"]))


def manifest(res: Result) -> dict:
    return {
        "source": res.source,
        "width": res.width,
        "height": res.height,
        "generator": "psd-liberator",
        "layers": res.layers,
        "warnings": res.warnings,
    }


def write_ora(res: Result, out: Path) -> None:
    image = ET.Element("image", {"version": "0.0.5", "w": str(res.width), "h": str(res.height)})
    root = ET.SubElement(image, "stack")
    _stack_xml(res.layers, root)
    xml = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(image, encoding="utf-8")
    with zipfile.ZipFile(out, "w") as z:
        # mimetype must be first and stored uncompressed
        z.writestr(zipfile.ZipInfo("mimetype"), "image/openraster", compress_type=zipfile.ZIP_STORED)
        z.writestr("stack.xml", xml, compress_type=zipfile.ZIP_DEFLATED)
        for name, data in res.files.items():
            z.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)


def write_folder(res: Result, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in res.files.items():
        if name.startswith("data/"):
            (folder / name[5:]).write_bytes(data)
        elif name == "mergedimage.png":
            (folder / "merged.png").write_bytes(data)
    (folder / "manifest.json").write_text(json.dumps(manifest(res), indent=2, ensure_ascii=False))
