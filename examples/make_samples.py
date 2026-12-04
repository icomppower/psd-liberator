"""Build generic sample PSDs into docs/samples/ for demos.

Each file exercises different features: groups, hidden layers, opacity and blend modes.
Run: python examples/make_samples.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from psd_tools import PSDImage
from psd_tools.api.layers import Group, PixelLayer
from psd_tools.constants import BlendMode

OUT = Path(__file__).resolve().parents[1] / "docs" / "samples"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(size):
    try:
        return ImageFont.truetype(BOLD, size)
    except OSError:
        return ImageFont.load_default()


def text_layer(txt, size, fill, pad=10):
    f = font(size)
    l, t, r, b = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), txt, font=f)
    im = Image.new("RGBA", (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - l, pad - t), txt, font=f, fill=fill)
    return im


def solid(w, h, rgb):
    return Image.new("RGB", (w, h), rgb)


def layer(psd, im, name, x, y, *, opacity=255, blend=None, hidden=False):
    lyr = PixelLayer.frompil(im, psd, name, top=y, left=x)
    lyr.opacity = opacity
    if blend:
        lyr.blend_mode = blend
    if hidden:
        lyr.visible = False
    return lyr


def flyer():
    W, H = 1080, 1350
    psd = PSDImage.new("RGB", (W, H))
    psd.append(layer(psd, solid(W, H, (24, 28, 44)), "Background", 0, 0))
    # big shapes
    shapes = Group.new(psd, "Shapes")
    psd.append(shapes)
    c = Image.new("RGBA", (700, 700), (0, 0, 0, 0))
    ImageDraw.Draw(c).ellipse((0, 0, 700, 700), fill=(0, 200, 170, 255))
    shapes.append(layer(psd, c, "Teal circle", 330, 120))
    s = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
    ImageDraw.Draw(s).polygon([(0, 600), (300, 0), (600, 600)], fill=(255, 90, 60, 255))
    shapes.append(layer(psd, s, "Orange triangle", 80, 420, blend=BlendMode.SCREEN))
    stripes = Image.new("RGBA", (W, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(stripes)
    for x in range(-260, W, 60):
        d.polygon([(x, 260), (x + 30, 260), (x + 290, 0), (x + 260, 0)], fill=(255, 255, 255, 255))
    shapes.append(layer(psd, stripes, "Stripes", 0, 820, opacity=40))
    # text group
    txt = Group.new(psd, "Headline")
    psd.append(txt)
    txt.append(layer(psd, text_layer("LIVE", 210, (255, 255, 255, 255)), "LIVE", 60, 980))
    txt.append(layer(psd, text_layer("FRI 8PM · THE WAREHOUSE", 46, (255, 210, 70, 255)), "Date line", 66, 1225))
    psd.append(layer(psd, text_layer("SAT 9PM (old)", 46, (255, 0, 0, 255)), "Old date", 600, 60, hidden=True))
    return psd


def app_icon():
    S = 1024
    psd = PSDImage.new("RGB", (S, S))
    psd.append(layer(psd, solid(S, S, (240, 240, 245)), "Canvas", 0, 0))
    icon = Group.new(psd, "Icon")
    psd.append(icon)
    sh = Image.new("RGBA", (840, 840), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((0, 0, 840, 840), 190, fill=(40, 30, 80, 255))
    icon.append(layer(psd, sh, "Shadow", 104, 132, opacity=90, blend=BlendMode.MULTIPLY))
    base = Image.new("RGBA", (840, 840), (0, 0, 0, 0))
    ImageDraw.Draw(base).rounded_rectangle((0, 0, 840, 840), 190, fill=(98, 70, 234, 255))
    icon.append(layer(psd, base, "Base", 92, 92))
    glyph = Image.new("RGBA", (500, 500), (0, 0, 0, 0))
    g = ImageDraw.Draw(glyph)
    g.rounded_rectangle((40, 140, 460, 420), 40, fill=(255, 255, 255, 255))
    g.polygon([(100, 140), (250, 30), (400, 140)], fill=(255, 255, 255, 255))
    g.ellipse((200, 200, 300, 300), fill=(98, 70, 234, 255))
    icon.append(layer(psd, glyph, "Glyph", 262, 250))
    hl = Image.new("RGBA", (840, 420), (0, 0, 0, 0))
    ImageDraw.Draw(hl).rounded_rectangle((0, 0, 840, 420), 190, fill=(255, 255, 255, 255))
    icon.append(layer(psd, hl, "Gloss", 92, 92, opacity=50, blend=BlendMode.SCREEN))
    badge = Image.new("RGBA", (220, 220), (0, 0, 0, 0))
    ImageDraw.Draw(badge).ellipse((0, 0, 220, 220), fill=(255, 59, 48, 255))
    bt = text_layer("3", 130, (255, 255, 255, 255), pad=0)
    badge.alpha_composite(bt, ((220 - bt.width) // 2, (220 - bt.height) // 2))
    psd.append(layer(psd, badge, "Notification badge (alt)", 780, 30, hidden=True))
    return psd


def sale_banner():
    W, H = 1600, 600
    psd = PSDImage.new("RGB", (W, H))
    psd.append(layer(psd, solid(W, H, (255, 214, 0)), "Background", 0, 0))
    dots = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(dots)
    for y in range(0, H, 40):
        for x in range((y // 40) % 2 * 20, W, 40):
            d.ellipse((x, y, x + 10, y + 10), fill=(230, 120, 0, 255))
    psd.append(layer(psd, dots, "Dot pattern", 0, 0, opacity=110, blend=BlendMode.MULTIPLY))
    copy = Group.new(psd, "Copy")
    psd.append(copy)
    copy.append(layer(psd, text_layer("WINTER SALE", 128, (20, 20, 20, 255)), "Title", 70, 120))
    copy.append(layer(psd, text_layer("Everything you own should be yours.", 44, (20, 20, 20, 255)), "Subtitle", 78, 320))
    badge = Group.new(psd, "Badge")
    psd.append(badge)
    circ = Image.new("RGBA", (380, 380), (0, 0, 0, 0))
    ImageDraw.Draw(circ).ellipse((0, 0, 380, 380), fill=(230, 30, 60, 255))
    badge.append(layer(psd, circ, "Badge circle", 1180, 110))
    pct = text_layer("-40%", 110, (255, 255, 255, 255))
    badge.append(layer(psd, pct, "Discount", 1180 + (380 - pct.width) // 2, 110 + (380 - pct.height) // 2))
    psd.append(layer(psd, text_layer("-25%", 110, (255, 255, 255, 255)), "Old discount", 1200, 250, hidden=True))
    return psd


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in [("flyer", flyer), ("app-icon", app_icon), ("sale-banner", sale_banner)]:
        p = OUT / f"{name}.psd"
        fn().save(p)
        print("wrote", p, f"{p.stat().st_size / 1e6:.1f} MB")
