# Wizard (character cosmetic)

Shop: Cosmetics > Characters > **Wizard** (Epic, 2500 coins). The shop preview loops the walk cycle ("CHARACTER / WALK").
In game it replaces the Survivor sprite (weapon, aiming, hit flash, death all work as for every character).

Art: your 8-frame walk sheet is the run cycle (columns 4-11, played by distance travelled like the Survivor's run, in reading order).
The source has no other poses, so these are derived from the walk frames: idle (planted-feet poses + 2% breathing bob), jump / fall (mid-stride
frames), jump_start / land (squashed planted pose), hurt (planted pose knocked back with a red flash). Replace them with hand-drawn frames any time:
edit `tools/bake_wizard_sheet.py` (or paint columns 0-3 and 12-17 of `assets/characters/wizard_sheet.png`) - same layout as `farmer_sheet.png`, 96px frames.

Files: `assets/characters/wizard_sheet.png` (+ .json), `wizard.png` (shop portrait), source in `tools/ui_sources/wizard_walk_source.png`.
Code: `COS.char_wizard`, `COS_SHEET` (character id -> own sheet + frame size), `drawPlayer()`, `paintCosmeticPreview()`; sheets must also be listed in `art.js`.
Add another own-art character by adding a `COS` entry + a `COS_SHEET` entry + the sheet. Test: `tests/t_wizard.py`.
