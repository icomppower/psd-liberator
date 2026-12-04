"""Build examples/poster.psd: a small layered PSD for demos and tests."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from psd_tools import PSDImage
from psd_tools.api.layers import Group, PixelLayer
from psd_tools.constants import BlendMode

W, H = 1200, 1600
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()

# Background gradient
bg = Image.new("RGB", (W, H))
d = ImageDraw.Draw(bg)
for y in range(H):
    t = y / H
    d.line([(0, y), (W, y)], fill=(int(20 + 200 * t), int(10 + 40 * t), int(60 + 40 * (1 - t))))

# Sun + glow
sun = Image.new("RGBA", (600, 600), (0, 0, 0, 0))
ImageDraw.Draw(sun).ellipse((50, 50, 550, 550), fill=(255, 200, 40, 255))
mask = Image.new("L", (800, 800), 0)
ImageDraw.Draw(mask).ellipse((100, 100, 700, 700), fill=255)
glow = Image.new("RGBA", (800, 800), (255, 120, 40, 0))
glow.putalpha(mask.filter(ImageFilter.GaussianBlur(60)))

# Skyline (multiply)
city = Image.new("RGBA", (W, 600), (0, 0, 0, 0))
cd = ImageDraw.Draw(city)
x = 0
import random
random.seed(7)
while x < W:
    w = random.randint(60, 140); h = random.randint(150, 520)
    cd.rectangle((x, 600 - h, x + w, 600), fill=(90, 40, 120, 255))
    x += w + random.randint(4, 20)

# Title
title = Image.new("RGBA", (1100, 340), (0, 0, 0, 0))
td = ImageDraw.Draw(title)
td.text((10, 0), "YOUR FILES", font=font(150), fill=(255, 255, 255, 255))
td.text((10, 170), "ARE YOURS.", font=font(150), fill=(255, 60, 90, 255))

sub = Image.new("RGBA", (1000, 60), (0, 0, 0, 0))
ImageDraw.Draw(sub).text((0, 0), "psd-liberator  //  punk software", font=font(44), fill=(255, 255, 255, 230))

notes = Image.new("RGBA", (500, 80), (0, 0, 0, 0))
ImageDraw.Draw(notes).text((0, 0), "TODO: hidden draft", font=font(50), fill=(0, 255, 0, 255))

psd = PSDImage.new("RGB", (W, H))
psd.append(PixelLayer.frompil(bg, psd, "Background", top=0, left=0))
g = Group.new(psd, "Sun")
psd.append(g)
gl = PixelLayer.frompil(glow, psd, "Glow", top=300, left=200)
gl.opacity = 160
g.append(gl)
g.append(PixelLayer.frompil(sun, psd, "Sun disc", top=400, left=300))
sk = PixelLayer.frompil(city, psd, "Skyline", top=H - 600, left=0)
sk.blend_mode = BlendMode.MULTIPLY
psd.append(sk)
psd.append(PixelLayer.frompil(title, psd, "Title", top=80, left=60))
psd.append(PixelLayer.frompil(sub, psd, "Tagline", top=H - 120, left=60))
n = PixelLayer.frompil(notes, psd, "Draft notes", top=1100, left=650)
n.visible = False
psd.append(n)

out = Path(__file__).with_name("poster.psd")
psd.save(out)
print("wrote", out)
