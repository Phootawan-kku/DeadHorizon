# Checkpoints (every 10 waves)

**Save:** when wave 10, 20, 30... begins, `saveCheckpoint()` stores a snapshot in `Meta.checkpoints[wave]` (localStorage, same save as coins/progression):
inventory (all materials, ammo, bandages...), magazines, run perks (+ pending perk picks), weapon in hand, kills / elite / boss kills / time.
The latest save for a given wave wins. A "CHECKPOINT SAVED" toast shows when it happens.

**Choose a start point:** Start (title screen, or the website's PLAY NOW) opens *SELECT START POINT* when at least one checkpoint exists:
NEW RUN (wave 1, starter kit) + every saved checkpoint + a locked card for the next one. The game-over screen has a "Checkpoints" button too.
`R` / Restart still means a fresh wave-1 run. With no checkpoint, Start behaves exactly as before.

**Restore:** `reset(cp)` -> `applyCheckpoint()`: supplies, perks, ammo, weapon, stats come back, full HP, ~5 s before the first spawn.
It starts at wave N itself (a boss wave) and does not overwrite the checkpoint it came from.

**Safety:** `sanitizeCheckpoints()` runs while loading a save (imported / hand-edited saves can't break a run); perk and weapon ids are validated
against the real tables when a checkpoint is listed or applied (`cpClean`). IMPORTANT: loadMeta() runs very early and swallows errors by returning a
blank save, so code used while loading must not depend on later declarations (see the comment above `cpInvKeys`).
The selector ignores clicks for 450 ms after it opens so the tap that opened it can't also pick an option.

Tests: `tests/t_checkpoint.py` (36 checks incl. phone taps, corrupted saves, reload persistence).

## Existing players (saves from before checkpoints)
A snapshot can only be saved while a run is being played, so old runs have none. Instead, every boss-wave checkpoint up to the player's
`Meta.stats.bestWave` that does not exist yet is unlocked as a LEGACY checkpoint (`addLegacyCheckpoints`, runs in loadMeta): wave N start point with the
plain starter supplies (72 ammo, 2 bandages, 1 grenade, no perks) - no free power. Their weapons / talents / cosmetics already persist in the save.
A real checkpoint (saved by reaching that wave) always replaces the legacy one. Capped at 50 entries. Tests: `tests/t_checkpoint_legacy.py`.
