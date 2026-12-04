"""psd-liberator command line."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import convert, write_folder, write_ora


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        prog="psd-liberator",
        description="Free layered .psd files: OpenRaster (.ora) for Krita/GIMP, plus per-layer PNGs and a JSON manifest.",
    )
    p.add_argument("inputs", nargs="+", help=".psd / .psb files")
    p.add_argument("-o", "--out", help="output directory (default: next to each input)")
    p.add_argument("--png-only", action="store_true", help="skip the .ora; write layers + manifest only")
    p.add_argument("--ora-only", action="store_true", help="skip the layer folder; write the .ora only")
    p.add_argument("-q", "--quiet", action="store_true", help="hide warnings")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    a = p.parse_args(argv)

    failed = 0
    for src in a.inputs:
        src = Path(src)
        out_dir = Path(a.out) if a.out else src.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            res = convert(src)
        except Exception as e:  # noqa: BLE001
            print(f"✗ {src.name}: {e}", file=sys.stderr)
            failed += 1
            continue
        made = []
        if not a.png_only:
            ora = out_dir / f"{src.stem}.ora"
            write_ora(res, ora)
            made.append(ora.name)
        if not a.ora_only:
            folder = out_dir / f"{src.stem}_layers"
            write_folder(res, folder)
            made.append(folder.name + "/")
        s = res.stats
        print(
            f"✓ {src.name} → {', '.join(made)}  "
            f"[{s['layers']} layers, {s['groups']} groups, {s['text']} text, "
            f"{s['rasterized']} rasterized, {s['skipped']} skipped]"
        )
        if not a.quiet:
            for w in res.warnings:
                print(f"    ⚠ {w}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
