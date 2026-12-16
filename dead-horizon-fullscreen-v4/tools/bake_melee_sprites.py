#!/usr/bin/env python3
"""Bake the baseball bat and fire axe in-hand sprites.
Run from the game folder:  python3 tools/bake_melee_sprites.py
Input : assets/weapons/_bat_source.png, _axe_source.png  (diagonal art: handle bottom-left, head top-right)
Output: assets/weapons/hires/bat.png, axe.png  (rotated so the handle points left and the head points right, like every other weapon sprite;
        stored at 3x of the in-game size and smoothed down - see dims in game-data.js)
The axe is also flipped so its cutting edge faces the way the swing travels (down)."""
from PIL import Image
import numpy as np, os
W = os.path.join(os.path.dirname(__file__), '..', 'assets', 'weapons')
def bake(src, out, angle, flip, ww):
    im = Image.open(os.path.join(W, src)).convert('RGBA')
    a = np.array(im); a[a[..., 3] == 0, :3] = 0          # no coloured halo around the rotated edge
    im = Image.fromarray(a).rotate(-angle, Image.BICUBIC, expand=True)
    al = im.getchannel('A').point(lambda v: 255 if v > 24 else 0)
    im = im.crop(al.getbbox())
    if flip: im = im.transpose(Image.FLIP_TOP_BOTTOM)
    h = round(im.height * (ww * 3) / im.width)
    im = im.resize((ww * 3, h), Image.LANCZOS)
    im.save(os.path.join(W, 'hires', out), optimize=True)
    print(out, im.size, 'in-game dims', [ww, round(h / 3)])
bake('_bat_source.png', 'bat.png', 44, False, 54)
bake('_axe_source.png', 'axe.png', 46, True, 50)
