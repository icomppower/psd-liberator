# psd-liberator

**You can cancel Adobe. Your files should be able to leave too.**

### ▶ Use it in your browser: **[icomppower.github.io/psd-liberator](https://icomppower.github.io/psd-liberator/)**

[![PSD Liberator demo](docs/demo.gif)](https://icomppower.github.io/psd-liberator/)

Drop a `.psd`, download the `.ora` or PNG layers. Runs entirely in your browser; nothing is uploaded. The command-line version below is for batch jobs and the highest fidelity (it renders layer effects).

`psd-liberator` turns a layered Photoshop file into open formats you can keep forever:

- **`.ora` (OpenRaster)**: opens in Krita, MyPaint and GIMP 3 with layers, groups, names, positions, opacity, visibility and blend modes intact
- **`<name>_layers/`**: every layer as a plain PNG, plus `manifest.json` describing the whole stack (and the actual words in any text layer)

No account, no cloud, no API keys. It runs locally on your own files.

![poster.psd in Photoshop format (left) and poster.ora rendered by Krita (right)](docs/before-after.png)

*Left: `examples/poster.psd`. Right: the converted `.ora`, opened and rendered by Krita.*

```
$ psd-liberator poster.psd
✓ poster.psd → poster.ora, poster_layers/  [7 layers, 1 groups, 0 text, 0 rasterized, 0 skipped]
```

## Install

```bash
pip install git+https://github.com/icomppower/psd-liberator
# or, from a clone
pip install -e .
```

Python 3.10+. Depends on [`psd-tools`](https://github.com/psd-tools/psd-tools) and Pillow.

## Use

```bash
psd-liberator file.psd                 # file.ora + file_layers/ next to the input
psd-liberator *.psd -o freed/          # batch, into a folder
psd-liberator file.psd --png-only      # just PNG layers + manifest.json
psd-liberator file.psd --ora-only      # just the .ora
```

`.psb` (large document) files work too.

## What comes across

| Photoshop | Output |
|---|---|
| Pixel layers | Exact pixels |
| Groups (nested) | Nested `<stack>` in ORA, nested `children` in JSON |
| Opacity, visibility, names, positions | Preserved |
| Blend modes | Mapped to ORA ops (multiply, screen, overlay, dodge, burn, soft/hard light, difference, exclusion, hue/sat/color/luminosity, linear dodge) |
| Text layers | Rasterized, **and** the text + font names saved in `manifest.json` |
| Shape, fill, smart-object layers | Rasterized at full quality |
| Masks, layer effects | Baked into the layer's pixels |
| Adjustment layers (levels, curves…) | Can't be represented in ORA; listed in the manifest with a warning |
| Clipping masks | Flattened to normal layers, with a warning |

Every compromise is printed as a warning, so nothing gets lost silently.

## How well it works

Tested against all **368** sample files in the `psd-tools` test suite (8/16/32-bit, RGB/CMYK/grayscale, PSD and PSB): **368 of 368 convert without errors**, and every `.ora` is structurally valid (also loads in [`pyora`](https://pypi.org/project/pyora/)).

For the 218 files that use only normal blending, we rebuilt the image from the exported layers and compared it to Photoshop's own merged preview: **145 match to within 1/255 per pixel**. The rest are mostly layer effects (strokes, drop shadows) and feathered masks, which the PSD rendering library approximates.

## Demo file

`examples/make_demo.py` builds `examples/poster.psd` (gradient, a group with a semi-transparent glow, a multiply skyline, a title, and a hidden draft layer):

```bash
python examples/make_demo.py
psd-liberator examples/poster.psd -o out/
# open out/poster.ora in Krita
```

## Manifest format

```json
{
  "source": "poster.psd", "width": 1200, "height": 1600,
  "layers": [
    { "name": "Title", "kind": "type", "file": "0003_title.png",
      "x": 60, "y": 80, "w": 1100, "h": 340,
      "opacity": 1.0, "visible": true, "blend": "normal",
      "text": "SALE", "fonts": ["Inter-Bold"] },
    { "name": "Sun", "kind": "group", "children": [ ... ] }
  ],
  "warnings": []
}
```

Layers are listed top to bottom, matching what you see in a layers panel.

## Why

Proprietary formats are lock-in by another name. Years of work end up in files only one vendor's subscription can fully open. `psd-liberator` is a small piece of adversarial portability: your layers, in formats anyone can read.

Built at Imbue's Punk Software Hack Night: Consumer Rights (Dec 3 2026). #punksoftware
