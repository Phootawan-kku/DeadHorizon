#!/usr/bin/env python3
"""Bake the dragon boss sheets for the game's right-facing renderer.
Run from the game folder:  python3 tools/bake_dragon.py
Inputs  (4x4 grids of 512px cells, dragon faces LEFT): assets/enemies/_dragon_walk_source.png, _dragon_attack_source.png
Outputs (4x4 grids of 256px cells, mirrored to face RIGHT): dragon_walk.png, dragon_attack.png, hires/boss.png (static art)
"""
from PIL import Image
import os, json
E = os.path.join(os.path.dirname(__file__), '..', 'assets', 'enemies')
SRC, OUT = 512, 256
def bake(name):
    im = Image.open(os.path.join(E, name)).convert('RGBA')
    assert im.size == (SRC * 4, SRC * 4), im.size
    out = Image.new('RGBA', (OUT * 4, OUT * 4))
    for r in range(4):
        for c in range(4):
            cell = im.crop((c * SRC, r * SRC, (c + 1) * SRC, (r + 1) * SRC)).transpose(Image.FLIP_LEFT_RIGHT)
            out.paste(cell.resize((OUT, OUT), Image.LANCZOS), (c * OUT, r * OUT))
    return im, out
walk_src, walk = bake('_dragon_walk_source.png')
_, atk = bake('_dragon_attack_source.png')
walk.save(os.path.join(E, 'dragon_walk.png'), optimize=True)
atk.save(os.path.join(E, 'dragon_attack.png'), optimize=True)
# static bestiary / corpse art = first walk pose, cropped and mirrored to face right
box = (40, 36, 484, 494)
boss = walk_src.crop(box).transpose(Image.FLIP_LEFT_RIGHT)
boss = boss.resize((boss.width // 2, boss.height // 2), Image.LANCZOS)
boss.save(os.path.join(E, 'hires', 'boss.png'), optimize=True)
meta = os.path.join(E, 'dragon_sheet.json')
m = json.load(open(meta))
m['note'] = 'Dragon boss. 4x4 walk and 4x4 attack sheets (256px cells) are mirrored to face RIGHT; the game mirrors them for facing left. Rebuild with tools/bake_dragon.py.'
m['groundY'] = 244; m['frameH'] = 256; m['bodyWidth'] = 215; m['flameReach'] = 128
m['walk'] = {'file': 'dragon_walk.png', 'frameW': 256, 'frames': 16, 'columns': 4, 'rows': 4}
m['attack'] = {'file': 'dragon_attack.png', 'frameW': 256, 'frames': 16, 'columns': 4, 'rows': 4,
  'sequence': ['ready x4', 'fire breath x5 (frames 4-8)', 'smoke / closing x3', 'rest x4'], 'fireFrames': [4, 8]}
json.dump(m, open(meta, 'w'), indent=1); open(meta, 'a').write('\n')
print('baked', walk.size, atk.size, boss.size)
