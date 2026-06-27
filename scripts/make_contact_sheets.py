"""Build contact-sheet montages of the generated characters for quick review.

Outputs to assets/characters/_contact/:
  nova.png            - all 8 Nova moods
  tier-1..tier-6.png  - villains grouped by menace tier
  all-villains.png    - full 50-villain grid
Composited on the deep-space navy bg (#14132B) so transparent PNGs read clearly.
"""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets", "characters")
OUT = os.path.join(ASSETS, "_contact")
os.makedirs(OUT, exist_ok=True)

BG = (20, 19, 43, 255)        # --space-bg
BG2 = (36, 31, 71, 255)       # --space-2
INK = (244, 243, 255, 255)    # --on-dark
MUTED = (160, 156, 200, 255)
CELL = 300
PAD = 16
LABEL_H = 34

roster = json.load(open(os.path.join(ASSETS, "roster.json"), encoding="utf-8"))


def font(sz, bold=True):
    for name in (["arialbd.ttf", "arial.ttf"] if bold else ["arial.ttf"]):
        try:
            return ImageFont.truetype(name, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def thumb(path):
    im = Image.open(path).convert("RGBA")
    im.thumbnail((CELL - 2 * PAD, CELL - 2 * PAD - LABEL_H), Image.LANCZOS)
    return im


def grid(items, cols, title, out_name):
    rows = (len(items) + cols - 1) // cols
    W = cols * CELL
    title_h = 70
    H = title_h + rows * CELL
    canvas = Image.new("RGBA", (W, H), BG)
    # vertical gradient
    top = Image.new("RGBA", (W, H), BG)
    for y in range(H):
        t = y / H
        c = tuple(int(BG[i] + (BG2[i] - BG[i]) * t) for i in range(3)) + (255,)
        ImageDraw.Draw(top).line([(0, y), (W, y)], fill=c)
    canvas = top
    d = ImageDraw.Draw(canvas)
    d.text((PAD + 6, 20), title, font=font(34), fill=INK)
    for i, (img_path, label, sub) in enumerate(items):
        r, c = divmod(i, cols)
        x0 = c * CELL
        y0 = title_h + r * CELL
        im = thumb(img_path)
        ix = x0 + (CELL - im.width) // 2
        iy = y0 + (CELL - LABEL_H - im.height) // 2
        canvas.alpha_composite(im, (ix, iy))
        d.text((x0 + CELL // 2, y0 + CELL - LABEL_H + 2), label,
               font=font(18), fill=INK, anchor="ma")
        if sub:
            d.text((x0 + CELL // 2, y0 + CELL - LABEL_H + 22), sub,
                   font=font(13, bold=False), fill=MUTED, anchor="ma")
    out = os.path.join(OUT, out_name)
    canvas.convert("RGB").save(out, quality=92)
    print("wrote", out, canvas.size)


# Nova moods
nova_items = []
for m in roster["nova"]["moods"]:
    p = os.path.join(ASSETS, "nova", f"nova-{m['mood']}.png")
    nova_items.append((p, m["mood"], ""))
grid(nova_items, 4, "NOVA  -  good-alien mentor (moods)", "nova.png")

# Villains by tier
SKULL = "*"
by_tier = {}
for v in roster["villains"]:
    by_tier.setdefault(v["tier"], []).append(v)

all_items = []
for tier in sorted(by_tier):
    items = []
    for v in by_tier[tier]:
        p = os.path.join(ASSETS, "villains", f"{v['id']}.png")
        name = v["name"].split(",")[0]
        items.append((p, name, v["elo"]))
        all_items.append((p, name, f"T{tier} {v['elo']}"))
    title = f"TIER {tier}  {'#'*tier}  Elo {by_tier[tier][0]['elo']}"
    grid(items, min(5, len(items)), title, f"tier-{tier}.png")

grid(all_items, 5, "EVIL-ALIEN ROSTER  -  50 opponents across 6 menace tiers", "all-villains.png")
print("done")
