#!/usr/bin/env python3
"""Builds the Wizard character cosmetic from the supplied 8-frame walk sheet tools/ui_sources/wizard_walk_source.png (1536x1024, transparent).

Outputs (assets/characters/):
  wizard_sheet.png   18 columns x 2 rows of 96x96 frames (2x the Survivor's 48px so the art keeps its detail; the game draws it into the same 60x60 box).
                     Same column layout as farmer_sheet.png:  idle 0-3 | run 4-11 | jump_start 12 | jump_up 13 | jump_apex 14 | fall 15 | land 16 | hurt 17
                     row 0 = facing right, row 1 = facing left (mirrored).
  wizard_sheet.json  layout notes
  wizard.png         96x144 portrait (shop card + preview)
RUN = your 8 walk frames in reading order (same scale, boots on one ground line, centred). The other states have no art in the source, so they are
derived from the walk frames: idle = the two planted-feet poses with a 1-2px breathing bob, jump/fall = mid-stride poses, land / jump_start = squashed
planted pose, hurt = planted pose knocked back with a red flash. Run from the project root:  python3 tools/bake_wizard_sheet.py
"""
import json
import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage as ndi

SRC, OUT = 'tools/ui_sources/wizard_walk_source.png', 'assets/characters/'
FR, GROUND, FIG_H, CX = 96, 94, 92, 47          # frame size, feet bottom edge (47*2 like the Survivor), figure height (hat included), centre x
src = Image.open(SRC).convert('RGBA')
a = np.array(src); a[..., 3] = np.where(a[..., 3] < 20, 0, a[..., 3]); src = Image.fromarray(a, 'RGBA')
lab, n = ndi.label(ndi.binary_dilation(a[..., 3] > 40, iterations=6))
boxes = [(o[1].start, o[0].start, o[1].stop, o[0].stop) for o in ndi.find_objects(lab)]
assert len(boxes) == 8, len(boxes)
boxes.sort(key=lambda b: (0 if b[1] < 300 else 1, b[0]))      # reading order
k = FIG_H / float(np.median([b[3] - b[1] for b in boxes]))

run = []
for (x0, y0, x1, y1) in boxes:
    f = src.crop((x0, y0, x1, y1)); ys, xs = np.nonzero(np.array(f)[..., 3] > 40); f = f.crop((0, 0, f.width, ys.max() + 1))
    w, h = round(f.width * k), round(f.height * k)
    g = f.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')
    c = Image.new('RGBA', (FR, FR), (0, 0, 0, 0)); c.alpha_composite(g, (round(CX - xs.mean() * k), GROUND - h)); run.append(c)

def shift(img, dx, dy):
    c = Image.new('RGBA', img.size, (0, 0, 0, 0)); c.paste(img, (dx, dy)); return c
def squash(img, sy, sx=1.0):
    """Scale the figure vertically (and optionally horizontally) while keeping the boots on the ground line."""
    bb = img.getbbox(); body = img.crop(bb); w, h = round(body.width * sx), round(body.height * sy)
    body = body.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')
    c = Image.new('RGBA', img.size, (0, 0, 0, 0)); c.alpha_composite(body, (round((bb[0] + bb[2]) / 2 - w / 2), GROUND - h)); return c
def flash(img, rgb, amt):
    p = np.array(img).astype(float); m = p[..., 3] > 0
    for i in range(3): p[..., i][m] = p[..., i][m] * (1 - amt) + rgb[i] * amt
    return Image.fromarray(p.astype(np.uint8), 'RGBA')

# idle: the two planted-feet poses, each followed by a 2% taller copy = a gentle breathing bob (feet stay on the ground line)
idle = [run[0], squash(run[0], 1.022), run[7], squash(run[7], 1.022)]
states = (idle                       # 0-3
          + run                      # 4-11
          + [squash(run[0], .90, 1.04),   # 12 jump_start (crouch)
             run[2],                      # 13 jump_up
             run[3],                      # 14 jump_apex
             run[6],                      # 15 fall
             squash(run[0], .88, 1.06),   # 16 land
             flash(shift(run[0], -6, 0), (255, 70, 60), .32)])   # 17 hurt (knocked back, red flash)
assert len(states) == 18
east = Image.new('RGBA', (FR * 18, FR), (0, 0, 0, 0))
for i, s in enumerate(states): east.paste(s, (i * FR, 0))
west = Image.new('RGBA', east.size, (0, 0, 0, 0))
for i, s in enumerate(states): west.paste(ImageOps.mirror(s), (i * FR + 2, 0))     # +2 keeps the centre where the east row has it
sheet = Image.new('RGBA', (FR * 18, FR * 2), (0, 0, 0, 0)); sheet.paste(east, (0, 0)); sheet.paste(west, (0, FR)); sheet.save(OUT + 'wizard_sheet.png')
json.dump({"note": "Wizard cosmetic. Same column layout as farmer_sheet.json but 96px frames. Built by tools/bake_wizard_sheet.py", "frame": FR, "rows": {"east": 0, "west": 1},
           "states": {"idle": [0, 4], "run": [4, 8], "jump_start": [12, 1], "jump_up": [13, 1], "jump_apex": [14, 1], "fall": [15, 1], "land": [16, 1], "hurt": [17, 1]}}, open(OUT + 'wizard_sheet.json', 'w'), indent=1)

# portrait from the ORIGINAL (high-res) idle pose so the shop card stays crisp
x0, y0, x1, y1 = boxes[0]; p = src.crop((x0, y0, x1, y1)); p = p.crop(p.getbbox())
s = min(88 / p.width, 136 / p.height); w, h = round(p.width * s), round(p.height * s)
ic = Image.new('RGBA', (96, 144), (0, 0, 0, 0)); ic.alpha_composite(p.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA'), ((96 - w) // 2, 144 - 4 - h)); ic.save(OUT + 'wizard.png')
print('wizard_sheet.png', sheet.size, '| wizard.png', ic.size, '| scale %.3f' % k)
