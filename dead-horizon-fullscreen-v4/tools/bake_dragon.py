#!/usr/bin/env python3
"""Bake the dragon boss sheets for the game's right-facing renderer.
Run from the game folder:  python3 tools/bake_dragon.py
Inputs  (4x4 grids of 512px cells, dragon faces LEFT): assets/enemies/_dragon_walk_source.png, _dragon_attack_source.png
Outputs (4x4 grids of 256px cells, mirrored to face RIGHT): dragon_walk_v2.png, dragon_attack_v2.png, hires/boss_v2.png (static art)
"""
from PIL import Image
import numpy as np
import os, json
E = os.path.join(os.path.dirname(__file__), '..', 'assets', 'enemies')
SRC, OUT = 512, 256
OUTLINE = None   # keep the supplied black outline. Set e.g. (64, 70, 76) to turn the near-black outline dark gray instead (higher = lighter)
def gray_outline(im):
    if OUTLINE is None: return im.convert('RGBA')
    a = np.array(im.convert('RGBA')).astype(float)
    rgb = a[..., :3]; mx = rgb.max(-1); mn = rgb.min(-1)
    m = (mx < 52) & (mx - mn < 20) & (a[..., 3] > 0)          # near-neutral dark pixels = outline (dark green shading is left alone)
    k = (1 - mx[m] / 52.0) * 0.3 + 0.5                        # darker pixel -> closer to the outline gray
    for i in range(3): rgb[..., i][m] = rgb[..., i][m] * (1 - k) + OUTLINE[i] * k
    a[..., :3] = rgb
    return Image.fromarray(a.clip(0, 255).astype('uint8'), 'RGBA')
def bake(name):
    im = Image.open(os.path.join(E, name)).convert('RGBA')
    assert im.size == (SRC * 4, SRC * 4), im.size
    out = Image.new('RGBA', (OUT * 4, OUT * 4))
    for r in range(4):
        for c in range(4):
            cell = im.crop((c * SRC, r * SRC, (c + 1) * SRC, (r + 1) * SRC)).transpose(Image.FLIP_LEFT_RIGHT)
            out.paste(cell.resize((OUT, OUT), Image.LANCZOS), (c * OUT, r * OUT))
    return im, gray_outline(out)
walk_src, walk = bake('_dragon_walk_source.png')
_, atk = bake('_dragon_attack_source.png')
walk.save(os.path.join(E, 'dragon_walk_v2.png'), optimize=True)
atk.save(os.path.join(E, 'dragon_attack_v2.png'), optimize=True)
# static bestiary / corpse art = first walk pose, cropped and mirrored to face right
box = (40, 36, 484, 494)
boss = walk_src.crop(box).transpose(Image.FLIP_LEFT_RIGHT)
boss = gray_outline(boss.resize((boss.width // 2, boss.height // 2), Image.LANCZOS))
boss.save(os.path.join(E, 'hires', 'boss_v2.png'), optimize=True)
meta = os.path.join(E, 'dragon_sheet.json')
m = json.load(open(meta))
m['note'] = 'Dragon boss. 4x4 walk and 4x4 attack sheets (256px cells) are mirrored to face RIGHT; the game mirrors them for facing left. Rebuild with tools/bake_dragon.py.'
m['groundY'] = 244; m['frameH'] = 256; m['bodyWidth'] = 215; m['flameReach'] = 128
m['walk'] = {'file': 'dragon_walk_v2.png', 'frameW': 256, 'frames': 16, 'columns': 4, 'rows': 4}
m['attack'] = {'file': 'dragon_attack_v2.png', 'frameW': 256, 'frames': 16, 'columns': 4, 'rows': 4,
  'sequence': ['ready x4', 'fire breath x5 (frames 4-8)', 'smoke / closing x3', 'rest x4'], 'fireFrames': [4, 8]}
json.dump(m, open(meta, 'w'), indent=1); open(meta, 'a').write('\n')
print('baked', walk.size, atk.size, boss.size)
