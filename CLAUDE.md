# Compact Inventory Icons by Expand (folder and repository: compact-magazine-icons)

## Merged mod

Also holds Compact Weapon Upgrade Kits since 1.2.0 (`*_compact_weapon_kits*` files, `tools/compact-kit-*.py`). Not tested in game as a merged package. Decisions and history of the merged mod: `docs/parts/compact-weapon-upgrade-kits/`.

Separate MO2 patch for `GAMMA.Mags.Reloaded-1.05`. Keep the 2-cell cap per axis and preserve every footprint within the cap. Artwork scale and case-by-case adjustments are fixed in the offline build. Both atlases apply an extra 10% reduction to magazines with a configured capacity of exactly 5 or 10 rounds. Avoid replacing source atlases because some are shared with weapons or other items.

`src/` is the exact ZIP payload, a FOMOD since 1.3.0: `00 Main` (standard DLTX + standard atlases, always installed), `01 HD Icons` (HD atlases, icon-override INIs, startup script; default option), `fomod/`, `readme.txt`. The build scripts in `tools/` still write to the old `src/gamedata` path: move their output into the matching folder. The standard DLTX is always active. With HD Inventory Icons Framework, the startup script loads a separate read-only icon override INI (100 pixels per logical cell, `inv_grid_scale = 2`) and picks the `_sm` variant when Scripted Mags is present (section `mag_ak12_default`). It divides display sizes by `inv_grid_scale` on the magazine HUD (all icons, ammo included) and in `utils_xml.set_icon` (our HD magazines only). Check inventory, magazine HUD and a `set_icon` window after changing the integration.

Scripted Mags: its new magazines have `!` records in the standard DLTX (skipped with a log warning when it is absent). It replaces the art of `mag_ak_5.45x39_fast` and `mag_nato_5.56x45_extended`; only the HD `_sm` INI can follow that, the static DLTX keeps the Reloaded art.

Build: `python tools/mags_build_hd.py` writes both atlases and all three configs from the local `G.A.M.M.A` profile plus Reloaded and Scripted Mags. It needs `dist/old/compact-magazine-icons/Compact_Magazine_Icons_by_Expand_0.1.0.zip` as the standard-artwork baseline.

## Related installed mods

- `GAMMA.Mags.Reloaded-1.05`: required; `mag_hud.script`.
- `[Mags] 5- Scripted Mags Verdatim`: extra magazines, replaced art.
- `HD_Inventory_Icons_Framework.19`: `icon_override`, `utils_xml` icon functions.
- `Kos' GRIP v1.6 (GAMMA Remastered Icon Pack)`: HD ammo icons shown on the magazine HUD.
- `UI Rework G.A.M.M.A. Style v1.6.3_beta1_ds`: replaces `utils_xml.set_icon`.

## Tested

Expand confirmed 0.2.0 (same `gamedata` as 1.0.0) in game with and without the framework. Expand confirmed 1.1.0 in game (2026-12-09).
