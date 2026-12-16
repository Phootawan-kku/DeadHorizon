DEAD HORIZON — Expanded Build / Input + Visual Sync Pass

Files
- index.html: public website / launcher
- game.html: playable game
- game-data.js: shared source of truth for weapons, enemies, recipes and controls
- assets/enemies/*.png: authored pixel-art enemy sprites used by the game and website
- assets/weapons/*.png: authored pixel-art weapon sprites used by the game and website
- assets/characters/player.png: player pixel-art sprite
- assets/items/*.png: pickup/inventory/crafting item icons
- assets/environment/: pixel-art hero scene, terrain tiles and props
- assets/effects/*.png: pixel-art combat, blood, dust and pickup effects
- art.js: single-load visual asset pipeline; gameplay state/collision remain independent

Input fix
- Pointer Events are now the primary mouse/trackpad path.
- Normal pointer aiming never depends on Pointer Lock.
- pointerup/pointercancel/window mouseup/blur/visibility/fullscreen all clear transient fire/input state.
- Canvas coordinates use getBoundingClientRect() and logical 960x540 coordinates, so CSS scaling, fullscreen and high-DPI displays are handled correctly.
- Pointer Lock is optional and can be toggled with P. It uses movementX/movementY only while document.pointerLockElement is the game canvas.
- pointerlockerror falls back to normal pointer aiming.
- Canvas does not use permanent pointer capture.
- Resize no longer steals focus on every resize.

Visual assets
The existing project did not contain external PNG/WebP/SVG enemy or weapon art; the game renders these entities procedurally with canvas rectangles. Therefore the website assets in this pass are compact SVG pixel-art representations built from those same implemented enemy/weapon identities and visual silhouettes. They are referenced by stable IDs from game-data.js rather than duplicated website-only data.

Debugging
- Add ?debug=1 to game.html to show FPS/entity/input/data diagnostics.
- P toggles optional relative pointer aiming.

Validation
- JavaScript syntax checked with Node.js.
- All 34 shared asset references were checked against files in the package.
- No while/for(;;) gameplay loops were found in the existing source.
- Full physical laptop-trackpad/manual browser testing cannot be simulated reliably in this container; the input paths were audited and the code was statically validated.


Loot/drop fix (V8)
- Root cause: the shared game-data.js enemy definitions no longer contained the original V3 `drops` tables, while game.html still read `ZT[z.t].drops`. Horizon Coins were awarded directly by `kill()`, so coins continued to work while the material loop had no entries to process.
- Restored the original V3 material/ammo/component drop tables for Walker, Runner, Tank, Spitter (the current ranged-enemy equivalent), Exploder and Boss using the existing item IDs.
- Kept the existing `PK` world-pickup pipeline, collision pickup, `add()` inventory path and crafting recipes unchanged.
- Added development-only `?debug=1` loot logging and shared drop-data validation.
- No new inventory, currency, or loot system was introduced. Newly added enemy types without a legacy drop table were left unchanged rather than inventing new balance.

Loot validation
- Node syntax checks passed for game-data.js and game.html's inline script.
- All configured drop IDs resolve to existing inventory items.
- Drop chances and quantity ranges are valid.
- Restored tables were compared against the original V3 configuration.
- 10,000-roll simulation produced loot for every configured enemy type.
- Full physical browser/manual gameplay testing is not available in this container; Chromium headless could not complete because the persistent RAF game loop prevents the headless command from terminating in this environment.

Input/multi-control fix (V9)
- Root cause: the prior transient-input helper mixed unrelated domains. `clearTransientInput()` cleared the entire keyboard map, so pressing TAB or losing Pointer Lock could erase held W/A/D/Space states. Pointer and keyboard state were therefore not independent.
- Replaced that behavior with separate held-key, pointer, and one-shot action state domains.
- TAB now only toggles the existing inventory/crafting panel and never clears movement or pointer/fire state.
- Pointer down/up/cancel/lost-pointer-capture only affect pointer/fire state; they never clear keyboard movement.
- Pointer Lock exit only clears pointer state; keyboard state remains intact.
- One-shot keyboard actions ignore auto-repeat while held movement keys continue to be represented continuously.
- Pointer movement is also observed at the game-stage level, so moving the cursor over a non-gameplay HUD element does not erase/freeze the aim coordinate.
- Visibility/blur still clear all input for stuck-key safety when the browser/window loses focus. Fullscreen changes clear pointer/action state without erasing held keyboard state.
- Existing Pause/Game Over/Fullscreen architecture and control bindings remain intact.

Multi-input validation
- Node syntax checks passed after the V9 changes.
- Static audit confirms there is no code path where pointer down/up clears the keyboard held-key map.
- Static audit confirms TAB no longer calls an all-input reset.
- Static audit confirms W/A/D/Space are stored independently and movement reads those independent states each frame.
- Static audit confirms pointer movement and mouse button state are separate from keyboard state.
- Automated headless browser interaction could not be completed reliably in this container because Chromium cannot finish the persistent requestAnimationFrame game loop; therefore physical laptop trackpad/Chrome/Edge/Firefox testing remains a local-machine validation item.


V10 VISUAL QUALITY PASS
- Replaced the previous presentation SVGs with authored hard-edged PNG pixel-art assets.
- Added a consistent dark post-apocalyptic palette, 2px-style block detailing, shared outlines and upper-left-biased highlights.
- Added player, all 14 enemy sprites, all 20 weapon sprites, item icons, terrain tiles, 12 environment props, a website/game hero scene and combat/loot effect sprites.
- Added art.js to preload visual assets once; no Image objects are created per frame.
- Gameplay collision, enemy dimensions, weapon stats, loot tables, recipes, inventory IDs, save data and controls were not changed.
- The canvas keeps imageSmoothingEnabled=false and the CSS pixel-art rendering path.
- Environment decoration is visual-only; resource nodes and gameplay hitboxes retain their existing state and dimensions.
- Website weapon/enemy cards now consume the same PNG paths from game-data.js.
- Browser automation in this environment is limited; syntax, asset-reference and static integration checks were performed.


V11 PATCH NOTES — BLANK CANVAS REPAIR
-------------------------------------
Root cause found in game.html:
- The renderer calls px(x, y, w, h, color) throughout the menu, world, effects,
  and HUD, but the px drawing primitive was missing. The first frame therefore
  threw a ReferenceError before drawing the scene.
- The requestAnimationFrame callback scheduled its next frame only after all
  rendering code completed. Any frame exception stopped the loop permanently.

Fixes:
- Restored a guarded pixel-rectangle drawing helper using Canvas 2D fillRect.
- Scheduled the next animation frame before processing the current frame, so a
  single frame exception cannot silently kill the game loop.
- Added a visible render-error overlay and console diagnostics in ?debug=1 mode.
- Kept existing gameplay data, controls, weapons, enemies, assets, save keys,
  crafting recipes, and progression logic unchanged.

Validation performed:
- JavaScript syntax check passed with Node.js.
- Audited 75 referenced PNG asset paths; no referenced assets were missing.
- Automated Chromium gameplay validation could not run in this environment
  because browser navigation was blocked by the environment policy. Please
  verify interactively after extraction using the run instructions above.


V12 — PLATFORM COMPATIBILITY + COSMETIC PREVIEW / EQUIP
-------------------------------------------------------
Platform audit:
- This project is a static browser HTML5 game using Canvas 2D and JavaScript.
- It has no package.json, native executable, native compiler target, or WebAssembly
  module in this distribution. Therefore it is not a standalone 64-bit executable.
- It runs inside the architecture of the installed browser/runtime. Modern 64-bit
  browsers can run it, but the HTML project itself does not have an x64/ARM64 binary.
- No unsupported “64-bit edition” label or fake architecture switch was added.
- Deployment remains static-host compatible (including Netlify drag-and-drop or
  publishing this folder as the site root).

Cosmetic system:
- Added a real collection grid with selectable items, rarity, owned/locked status,
  coin price, DEFAULT/PREVIEW mode, and a large sprite preview.
- The preview uses the same player, weapon, and effect PNG assets as gameplay.
- Character and weapon skins are applied through cached, tinted copies of the
  actual sprites; effect skins tint existing impact/spark art.
- Equipped character/effect IDs persist in the existing deadHorizonMetaV5 save.
- Weapon skins are stored per weapon ID in equipped.weapons, and are applied to
  the player's currently held weapon. The existing generic equipped.weapon field
  remains readable for compatibility.
- Purchase checks ownership and coin balance before charging; duplicate purchase
  is blocked. Equipping is free and does not alter gameplay statistics.
- Thai status messages and temporary success/failure toasts are included.
- Cosmetic sprites do not change collision, hitboxes, weapon stats, or damage.

Validation performed for V12:
- Node.js syntax check passed for the inline JavaScript in game.html.
- Audited 36 distinct referenced asset paths across game.html, art.js, and
  game-data.js; all referenced paths exist in this project.
- Browser end-to-end testing could not be completed in this environment:
  navigation to the local test server was blocked by policy, and headless
  Chromium exited during GPU initialization. Cosmetic interactions and gameplay
  visuals therefore still require interactive verification on a desktop browser.
- No native binary was produced because this is a static HTML5/Canvas project.


V13 — HIGH-DETAIL PIXEL ART PASS
--------------------------------
- Re-authored the player sprite with hood, amber goggles, face covering, tactical
  vest, backpack, layered clothing, gloves, knee pads, boots, and material shading.
- Re-authored all implemented enemy sprites and weapon sprites with distinct
  silhouettes and details.
- Added five tree variants and deterministic in-world variation.
- Re-authored key props and terrain tile textures.
- Updated art.js to preload the tree family; updated game.html to choose a tree
  variant by world position. Gameplay logic and collision/data files are unchanged.
- Automated checks performed: JavaScript syntax, referenced asset paths, PNG
  readability and dimensions. Browser gameplay screenshot/regression tests were
  not available in this environment; please verify in the running game.


V14 GAME FEEL & PRESENTATION OVERHAUL (see V14_GAME_FEEL_REPORT.md)
- New: audio.js (procedural WebAudio engine, no audio files). New control: M = mute/unmute.
- Audio settings: pause menu and META -> SETTINGS (master / effects / ambience / mute), saved on this device.
- Run locally:  python3 -m http.server 8080   then open http://localhost:8080/index.html
- Debug/test hook: open game.html?debug=1 (exposes window.__DH for the scripts in tests/). Not present in normal play.
- Deployment is unchanged: static files, publish this folder as the site root (Netlify drag-and-drop works).


Runner zombie sprites (V19)
- assets/enemies/runner_sheet.png (+ .json): 48x48 frames, cols = idle, jump, then 8 run frames, row 0 faces right, row 1 faces left.
- game.html runnerDraw(): picks idle (next to player), run (moving, 8-frame cycle with swinging legs) or jump (airborne).
- Applies to enemy type 'fast' (Runner). assets/enemies/fast.png (website/fallback/corpse icon) is now the idle runner.

Rock sprites (V21)
- assets/environment/props/rock_a..rock_d.png (48x48): harvestable rocks (E = mine, drops stone) now use these 4 sprites instead of the old rubble sprite.
- game.html drawResource(): variant chosen from the rock's world x, so every rock keeps the same look; rock health bar sits just above the rock.

Dirt block floor (V22)
- assets/environment/tiles/dirt_block_1..6.png (48x48, 40x40 body): the floor is now built from these blocks (pixelTexturedGround in game.html).
- 40px cells in rows under the surface, drawn in 8px strips so the top edge follows gyAt() exactly. Block 5 (grass top) is used mostly on the surface row; the other five fill the rows below. Variant per cell is a fixed hash of world column + row.
- The old 32px ground tiles are still loaded but no longer used for the floor.

Continuous dirt floor (V23)
- The floor is now one continuous texture, assets/environment/tiles/dirt_floor.png, baked from the six dirt blocks by tools/bake_dirt_floor.py.
- Block outlines are removed and neighbouring blocks are dither-blended horizontally and vertically, so there are no grid lines. Grass tufts sit on top.
- game.html pixelTexturedGround() draws it in 8px strips that follow gyAt(). To re-roll the layout or change blend width, edit the constants in tools/bake_dirt_floor.py and run it from the project root.
- dirt_block_1..6.png are kept as the bake inputs.

ESC = pause fix (V24)
- Cause 1: in fullscreen the browser uses ESC to leave fullscreen, and index.html treated "left fullscreen" as "exit game". Now it only pauses (game stays open, windowed) and RESUME re-enters fullscreen. Only the EXIT GAME buttons close the game.
- Chromium: Keyboard Lock is requested while fullscreen so ESC reaches the game and pauses without leaving fullscreen (hold ESC ~2s to leave fullscreen).
- Cause 2: RESUME and EXIT GAME in the pause menu were both position:absolute on the same spot, so clicking RESUME hit EXIT GAME. They are now side by side.
- ESC while the pointer is locked also pauses now.

Crafting materials now drop (V25)
- Metal, Electronics, Fuel and Chemicals had no source, so 17 of 22 recipes (and all 8 attachments) could never be crafted. They now drop from zombies (game-data.js enemies[*].drops):
  Metal: Walker 10%, Crawler 20%, Brute 50%, Armored 60%, Tank 80%, Boss 8-14
  Electronics: Runner 12%, Leaper 18%, Screamer 30%, Hunter 35%, Boss 3-6
  Fuel: Tank 20%, Exploder 50% (1-3), Boss 3-6
  Chemicals: Walker 4%, Swarm 6%, Exploder 15%, Spitter 40%, Mutant 55%, Boss 3-5
- Enemies that spawn from a given wave onward are the main source for that material, so early waves give Metal (Walker/Crawler) and a little Electronics/Chemicals, and the rest unlock as new zombie types appear.
- The MAPS[*].loot lists in game.html are still unused.

M9 bayonet combat knife + skins (V26)
- The Combat Knife now uses the M9 bayonet art (assets/weapons/knife.png = default M9; the old knife art is replaced).
- Four M9 skins live in the COSMETICS shop (game.html COS: knife_m9_*). Sprites: assets/weapons/m9/<name>.png (horizontal, used in hand/HUD/armory) and <name>_thumb.png (diagonal original, used in the shop).
    Default  - free, owned and equipped from the start (new saves and migrated old saves)
    Tiger Tooth - Rare, 1500 coins
    Fade        - Epic, 3000 coins
    Gold        - Legendary, 4800 coins
- Skins marked wp:'knife' always target the Combat Knife (no need to wield it to equip). Unequipping a skin returns to the default M9. Generic weapon tints (Rusted/Military/...) still work and replace the M9 skin on that weapon while equipped.
- weaponArt(id) returns the equipped skin's image for HUD slots, the ammo panel and the armory list.

Glock pistol + animation (V27)
- Pistol sprite replaced with the new Glock. Layers (48x24 canvas, built by tools/bake_glock_layers.py): assets/weapons/pistol_body.png, pistol_mag.png, pistol_slide.png; assets/weapons/pistol.png is the assembled idle sprite (used for the muzzle position); pistol_icon.png (64x24) is used for the HUD, armory and shop.
- Animation rig in game.html (drawPistolRig / pistolRigState, PISTOL_SLIDE_T):
    Fire    - slide kicks back ~3px and returns in 0.13s, plus the existing recoil, muzzle flash and casing
    Empty   - slide locks back when the magazine is empty
    Reload  - magazine slides out (12-30% of the reload), is gone (30-50%), slides back in (50-58%), then the slide is racked (85-97%). Matches the existing reload sounds.
- Weapon skins (Rusted/Military/...) tint every layer. weaponDims("pistol") is 48x24 and muzzleWorld() now uses the real image size instead of a fixed 64x24.
- V28: pistol made smaller in hand (about 0.75x of V27, 22x17 px) so it matches the character; rebuilt with tools/bake_glock_layers.py (S=0.51). Change S/CW/CH there and weaponDims('pistol') in game.html to resize again.

Pump shotgun + animation (V29)
- Shotgun sprite replaced with the new pump shotgun, rotated horizontal and built by tools/bake_shotgun_layers.py. Layers (54x20): assets/weapons/shotgun_body.png, shotgun_pump.png; shotgun.png is the assembled idle sprite (muzzle position); shotgun_icon.png (64x24) for HUD/armory/shop.
- Animation rig in game.html (drawShotgunRig / shotgunRigState):
    Fire   - recoil + muzzle flash as before; then ~0.16s later the pump racks back and forward (0.46s total), ejecting the red spent shell at full back (replaces the old instant casing)
    Reload - shells are pushed up into the loading port one at a time at the existing shell_in marks (10/30/50/70%), then the pump is racked at 88-98%
- Weapon skins (tints) apply to both layers.

Rigged weapon skins: Pistol + Pump Shotgun (V30)
- Four new weapon cosmetics in the COSMETICS shop (META -> COSMETICS), all cosmetic-only (no stat changes):
    Pistol | Redline          Rare   1500   black Glock 19, red trim, red-dot sight
    Pistol | CT Tactical      Epic   2500   Glock 19 with weapon light + red-dot sight
    Pump Shotgun | Heirloom   Rare   1200   dark-red wood stock, brass barrel
    Pump Shotgun | Blue Arc   Epic   3000   black with blue energy lines
  Names, rarities and prices are plain entries in the COS table in game.html (search "pistol_redline") - edit freely.
- Each skin carries its own animation layers so the slide kick / magazine drop / pump rack keep working:
    Glock  : assets/weapons/skins/<id>/body.png, slide.png, mag.png   (48x24, same canvas as the default rig)
    Shotgun: assets/weapons/skins/<id>/body.png, pump.png             (54x20, same canvas as the default rig)
    Both  : icon.png (64x24 HUD / armory icon), thumb.png (48x48 original export used by the shop preview)
  Skins are aligned so the barrel tip sits on the same pixel as the default gun, so muzzle flash / bullet origin are unchanged.
- tools/bake_skin_layers.py rebuilds everything from the original 48x48 exports kept in tools/skin_sources/.
  To add another skin: drop the 48x48 export in tools/skin_sources/, add it to SRC (+ PISTOL split rows or SHOTGUN forend rect)
  in the script, run `python3 tools/bake_skin_layers.py` from the project root, add its id to SKINS in art.js, and add a
  COS entry using skinArt(id, layers, weaponId) in game.html.
- game.html changes: COS entries + skinArt() helper, COS_DESC (Thai), weaponArt() (rig skins use their own icon),
  drawPistolRig/drawShotgunRig take an optional layer set (per-skin shell-port offset via rig.shell), shop DEFAULT/PREVIEW
  falls back to <weapon>_default_thumb.png when a weapon has no default-skin entry.
- No default-skin entry was added for pistol/shotgun on purpose: the existing generic tints (Rusted/Military/Toxic/Carbon/Gold)
  keep working on the stock guns. "Unequip" on a rigged skin returns to the stock gun.
- Verified in headless Chromium (tests/t_weapon_skins.py): all assets load with no failed requests or console errors; buy/equip/
  unequip through the real UI; coins charged once; equipped skin persists across reload; unknown/un-owned ids are stripped on load;
  in-hand rendering checked while idle, firing and reloading for all four skins.

AK-47 art + skins for the Assault Rifle (V30)
- The default Assault Rifle now looks like a wood-and-steel AK-47 (assets/weapons/rifle.png 48x24, HUD icon rifle_icon.png 64x24).
  Stats are unchanged. weaponDims() draws it 1:1 (48x24) like the pistol.
- Three cosmetic-only skins in META -> COSMETICS (they only apply while wielding the Assault Rifle):
    AK-47 | Arctic Ghost    Rare        1500   ice-white receiver, blue-grey shading
    AK-47 | Neon Circuit    Epic        3000   deep-purple body, cyan circuit lines
    AK-47 | Royal Bengal    Legendary   4800   gold with black tiger stripes, dark wood furniture
  Names / rarities / prices are plain COS entries in game.html (search "rifle_neon_circuit") - edit freely.
- These are single-sprite skins (the AK has no animated parts): COS entries use the new skinImgArt(id, weaponId) helper
  (img = skins/<id>/body.png drawn in hand, icon.png for the HUD / armory, thumb.png = the original 48x48 export for the shop).
- tools/bake_ak_skins.py rebuilds everything from the original exports in tools/skin_sources/rifle_*.png. Each skin is shifted
  vertically so its barrel row matches the default AK (game.html measures the muzzle from rifle.png), so flash / bullets are unchanged.
- Tests: tests/t_ak_skins.py (buy / equip / unequip / persistence / un-owned id stripping / asset loading, plus close-up screenshots).

Wave / Hostiles HUD frame (V30)
- The top-centre wave panel now uses the supplied apocalypse frame (assets/ui/wave_panel.png, 213x87, drawn 1:1 - never stretched).
  Layout: WAVE number | HOSTILES count, with the wave progress bar along the bottom of the window. Boss waves tint the window red
  and read "BOSS WAVE"; between waves it shows NEXT WAVE + countdown with a blue tint; each new wave gives a short amber flash.
- Event banner (AIRDROP / HORDE ...) and the boss health bar sit below the frame (event banner follows UX.waveBottom; CSS #boss-hud top: 21%).
- tools/bake_wave_panel.py builds the image from tools/ui_sources/wave_frame.png: it cuts a band out of the middle of the full frame
  (args: first and last cut row, default 52 100) and swaps the busy art scene for a darkened, tiled calm metal plate so text stays readable.
  The interior window is 163x32 at (25,27); if you re-bake with another cut, update those numbers in UX.drawWavePanel (game.html).
- If the image fails to load the HUD falls back to the old plain panel.

Scene background (V30)
- The sky / moon / procedural skyline are replaced by a painted ruined-city backdrop: assets/environment/dead_horizon_bg.png (960x540).
  drawBackdrop() in game.html tiles it horizontally with every other tile mirrored (seamless) and scrolls it at a slow parallax (BG_PAR = .07).
- tools/bake_background.py rebuilds it from tools/ui_sources/dead_horizon_bg.png (centre-crop to 16:9, one resample to the 960x540 logical canvas).
- It applies to every map. If the image fails to load, the old sky + skyline are drawn instead.

Health bar (V30)
- The health bar is the supplied biohazard / blood-vial art, rebuilt as three 1:1 layers (tools/bake_health_bar.py from tools/ui_sources/health_bar.png):
  assets/ui/health_empty.png (cracked plate), health_fill.png (blood, clipped to current HP), health_frame.png (frame + medallion, drawn on top).
- Live effects: pale trail for HP just lost, liquid-front edge on the fill, red pulse + medallion glow under 30% HP, green heal glow, white hit flash,
  small shake on damage, outlined "HP / MAX" number. Drawn by UX.drawHealth (game.html); window = 178x26 at (42,12) inside the 228x51 frame.
- If the images fail to load the old segmented bar is drawn instead.

Double Barrel art (V30)
- The Double Barrel shotgun uses the supplied side-by-side art: assets/weapons/double.png (58x20 in hand, 1:1 - matches the existing weaponDims) and
  assets/weapons/double_icon.png (64x24 HUD / armory icon, set as `icon` in game-data.js). Stats are unchanged.
- tools/bake_double_barrel.py rebuilds both from tools/ui_sources/double_barrel.png (premultiplied-alpha downscale, mild sharpen, crisp alpha, 1px dark outline).
  The muzzle is measured from double.png's right-most opaque column, so flash / pellets leave from the new barrel tip automatically.

DRAGON BOSS (replaces the old "Abomination")
- The wave-10 boss (data key `boss`) is now the Dragon: 160x124 on screen, 1400 HP, hitbox 100x96.
- Art: assets/enemies/dragon_walk.png (16 walk frames from the supplied 4x4 sprite sheet) and dragon_attack.png (5 frames: ready, mouth opens, FIRE BREATH, closing, rest).
  assets/enemies/hires/boss.png is the static sprite used for the corpse and the website bestiary.
  Source art: assets/enemies/_dragon_walk_source.png. To rebuild the legacy attack sheet and then install the supplied walk sheet, run `python3 tools/bake_dragon.py` followed by `node tools/install_dragon_walk.js`.
- Behaviour (game.html, dragonThink): walks in (frame follows distance travelled), stops ~60px away, and when the player is within
  150px starts a 1.04s fire-breath. The flame damages once per breath, only in front of the dragon, within 172px and when the player is not
  jumping clear (60px vertical tolerance). 1.1s pause between breaths. The wind-up (0.36s) can be dodged.

CREEPOO (replaces the old "Exploder")
- Enemy key stays `exploder` (spawns from wave 10 like before). 48 HP, speed 105, 45 damage, hitbox 26x58, drawn 30x62.
- Art: assets/enemies/creepoo_sheet.png (cols 0-7 waddle cycle, 8 idle, 9 white flash), creepoo_blast.png (8-frame explosion),
  hires/exploder.png (static sprite for the corpse + website bestiary). Source: assets/enemies/_creepoo_source.png (front view is used).
  Rebuild with:  python3 tools/bake_creepoo.py
- Behaviour (game.html, creepooThink): runs at the player; within 70px it stops, hisses (audio `fuse_hiss`), swells and strobes white for 0.85s,
  then explodes (radius 120, same damage as before) with the blast animation + green block debris. Moving more than 105px away makes the fuse
  cool down; killing it during the fuse defuses it (no explosion, normal corpse and loot). A Creepoo that explodes leaves no corpse or blood.

DIFFICULTY RETUNE (waves 10+) — all in game.html, search for "Balance" / "veteran bonus"
- Zombies per wave: waveCount = min(old formula, 4+1.5w+.07w^2).  w10 68->26, w20 233->62, w30 498->112.  Waves 1-4 are unchanged.
- Zombie HP per wave +4% (was +12%), damage +3% (was +5%), speed +1% capped at +30% (was +1.5% capped at +50%).
- Veteran bonus: player damage +3% per wave after wave 4 (cap +75%) in dmgOut(), so shots-to-kill stays ~1.2x of wave 1 instead of 3.3x at wave 20.
- Max zombies alive at once 20 -> 12 (HORDE event 28 -> 18); spawn gap 1.25-.025w (min .25s) -> 1.4-.02w (min .6s). HORDE adds up to 12 (was 20).
- Enemy mix: tougher types (spitter/screamer/exploder/armored/leaper/hunter) appear in smaller shares. Elite chance max 18% -> 10%.
- Dragon: extra HP per 10 waves +20% (was +35%).  Wave-clear heal 15% -> 25% of max HP.

VENOM (replaces the old "Spitter")
- Enemy key stays `spitter` (same spawn waves as before). 62 HP, speed 48, damage 12, hitbox 34x58, drawn 64x66.
- Art: assets/enemies/venom_idle.png (8 sway frames), venom_walk.png (8 slither frames), venom_attack.png (6 frames: ready, rear back,
  strike, SPIT, recover, settle), hires/spitter.png (static sprite for the corpse + website bestiary).
  Source art: assets/enemies/_venom_source/{idle,walk,attack}.png.  Rebuild with:  python3 tools/bake_venom.py
- Behaviour (game.html, venomThink): slithers toward the player until ~300px, stops and rears up when within 420px, then spits a glob of venom
  (frame 3). The glob flies on a flat arc aimed at where the player stood when it was launched, so moving or jumping dodges it. A hit deals
  80% of the Venom's damage once (the old Spitter's acid did about 1 damage per hit). 1.5s pause between spits.

MAGIC WAND SKILLS (Fire / Ice) — press Q to cycle
- The wand (`wand` in game-data.js) now has `skills`: FIRE and ICE. Q switches element (the HUD shows [Q] FIRE/ICE above the ammo box,
  the hotbar slot shows a coloured dot, the wand tip sparkles in the element colour). Q does nothing for other weapons.
- Every cast is a projectile that ERUPTS into an animated burst when it hits an enemy or the ground (assets/effects/wand_{fire,ice}_burst.png,
  10 frames: erupt, hold, dissolve). Source art: assets/effects/_wand_source/.  Rebuild with:  python3 tools/bake_wand_fx.py
- FIRE (dmg x1, normal cast speed, radius 72): area damage + stacking burn (7/s, 4s, up to 3 stacks, ignores armor). Thaws frozen enemies.
- ICE (dmg x.8, casts 30% slower, radius 84): area damage + chill (45% slower, 3.5s). A 2nd hit freezes the enemy solid for 2s: it can't move,
  attack or jump and takes +25% damage; 3s freeze immunity afterwards. Ice also extinguishes burning enemies.
- Bosses can't be frozen (only slowed 25%). Enemies can define res:{fire,ice} multipliers in game-data.js; the Dragon has fire .5 / ice 1.3.
- Tuning lives in the `skills` array (game-data.js) and the "WAND SKILLS" block in game.html (elemBurst, chill, cycleSkill).
- tests/t_wand.py covers the skills, the Q key, area burn, chill/freeze/thaw/douse, and boss rules (28 checks).

CRAWLER (new sprite + animation: torso-only crawler, 8 poses)
- Sources: assets/enemies/_crawler_source/pose_1..8.png (8 separate poses with a checkerboard and, for some, a ground shadow baked into the pixels).
  tools/bake_crawler.py removes the checkerboard and the baked shadows, rescales the poses so the head has the same size in each
  (the FIX list at the top of the tool), aligns them on one ground line / body centre and writes assets/enemies/crawler_sheet.png (+ .json)
  and hires/crawler.png (static sprite for the corpse + bestiary). Re-run it after changing a pose image.
- Drawn 90x40 (VIS.crawler), hitbox 46x30. Frames face right and are mirrored.
- Animation (crawlerDraw in game.html): WALK cycles the 8 poses in the order you supplied, driven by distance travelled (no sliding; chill/freeze slow it);
  IDLE = the snarling "up" pose (pose 2) with breathing; BITE = wind-up (rears up, leans back) in the last 0.3s of the cooldown next to the player,
  then on the hit a 0.46s lunge (pose 6 "lunge up" -> pose 5 claw -> pose 2) with a forward offset. Damage is unchanged (9 dmg, 0.8s between bites).

HITBOX FIX (enemy hit areas now match their sprites)
- Bullets, the hitscan sweep and melee test |x - z.x| < w/2 + 4 horizontally and z.y - h < y < z.y vertically (w,h from game-data.js; the sprite is drawn
  from 3px below the feet). Most enemies had h about 20-30px shorter than their sprite, so shots at the head/upper body passed through.
- Measured every sprite's real on-screen extent (all animation frames) and set h to the visible height. Widths were already OK for most enemies;
  changed: Runner 18->26 (its sprint pose is 42px wide), Swarm 14->18, Dragon 100x96 -> 120x120 (wings/head), Venom 34x58 -> see below.
  Walker 20x57, Runner 26x55, Tank 32x71, Screamer 20x60, Creepoo 26x62, Armored 24x61, Leaper 22x56, Brute 38x75, Swarm 18x44, Mutant 30x67, Hunter 20x56.
- Enemies whose shape changes now have pose-dependent boxes: Crawler (per-pose table CRW.hb, 22-46px tall, 53-66 wide), Venom (slithering 80x52,
  rearing/spitting 50x66, VEN.box) and Creepoo (the box swells with the sprite during the fuse).
- Debug aid: open game.html?hitbox=1 (add &debug=1 for the debug hooks) to draw every enemy's hit area as a green outline.

NEW TITLE SCREEN (replaces the old plain panel)
- Artwork: assets/ui/title_screen.png (1024x765, painted frame + title + Start plate). Drawn by drawTitleScreen() in game.html (menu state only;
  the YOU DIED overlay is unchanged).
- The artwork is 4:3 and the game canvas 16:9, so it is fitted to the full height and the side bars are filled with a dimmed, enlarged copy of it.
- The painted plate is the real Start button (TITLE.btn = its rectangle in artwork pixels): hover glow + amber outline, hover sound, pointer cursor.
  Extras: the red alarm lamp blinks, the amber light breathes, embers drift upwards, fade-in on load.
- Enter also starts the game (ignored while the META dialog is open or an HTML button has focus). A click anywhere on the title acts exactly like Start
  (it now runs the same startFromTitle() routine, including fullscreen).
- To swap the artwork: replace assets/ui/title_screen.png; if the plate moves, update TITLE.btn / TITLE.lamp / TITLE.amber (artwork pixel coordinates).
- Tests: the helpers in tests/ now click the new plate position (441/540 of the canvas height instead of 342/540).

INVENTORY / CRAFTING PANEL: rust + hazard-stripe style (from the supplied mock-up)
- Art (assets/ui/): panel_frame.png (border-image: left rail, hazard/steel top+bottom bars, mirrored right rail), panel_vines_{tl,tr,bl,br}.png (pixel
  vines over the corners), panel_rust.png / panel_card.png / panel_steel.png (tileable textures). Source mock-up: assets/ui/_panel_mockup.png.
  Rebuild with:  python3 tools/bake_panel_ui.py
- CSS: the "INVENTORY / CRAFTING PANEL" block at the end of the <style> in game.html. Everything is scoped to #panel because .meta-actions and
  button.r are shared with the META menu. Frame = border-image (slice 18/14/19/14); the vines are ::before/::after so they stay put while the list scrolls.
- renderPanel() now wraps the content in <div class="pscroll"> (the only scrolling element; its scroll position is kept across re-renders), prints
  quantities as "x72", adds the blinking <i class="lamp"> to the Profile / Armory plate, and marks crafting status with classes (.st.no/.ok/.own).
- Look: amber letter-spaced headings with a double rule, rust-brown rows with a rarity bar, riveted steel Profile / Armory plate between hazard strips,
  near-black rusty crafting cards with a steel rim (green rim when craftable, amber on hover), steel scroll bar (Chrome/Safari; Firefox gets thin native).
- Panel is 396px wide (40% max) and sits just under the META / EXIT buttons, clear of the hotbar.
