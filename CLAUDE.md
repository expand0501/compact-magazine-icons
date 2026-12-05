# Compact Magazine Icons

Separate MO2 patch for `GAMMA.Mags.Reloaded-1.05`. Keep the 2-cell cap per axis and preserve every footprint within the cap. Artwork scale and case-by-case adjustments are fixed in the offline build. Both atlases apply an extra 10% reduction to magazines with a configured capacity of exactly 5 or 10 rounds. Avoid replacing source atlases because some are shared with weapons or other items.

`src/` is the exact ZIP payload. The art was resolved in profile `v33 - going even crazier` and in profile `G.A.M.M.A` with Reloaded enabled for the static comparison. The standard DLTX is always active. With HD Inventory Icons Framework, the startup integration loads a separate read-only icon override INI that uses 100 pixels per logical cell and `inv_grid_scale = 2`. The loadout HUD uses the same HD texture coordinates and normalizes the display dimensions in its own namespace. Check both inventory and HUD after changing the framework integration.

Expand confirmed the 0.2.0 build works in game with and without HD Inventory Icons Framework. Version 1.0.0 keeps the tested `gamedata` files byte-for-byte.
