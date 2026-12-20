# Changelog

## 1.3.0

- The ZIP is now a FOMOD installer with two options: HD Icons (default, same files as before) and Standard icons (smaller install, no HD files). Icons are unchanged.

## 1.2.0

- Compact Weapon Upgrade Kits 1.0.1 merged in; the mod is now "Compact Inventory Icons". Icons are unchanged. Remove the separate kits mod.

## 1.1.0

- Added compact icons for the magazines of Scripted Mags. The mod works with and without it. With HD Inventory Icons Framework the two magazines whose artwork Scripted Mags replaces use its art; without the framework they keep the Mags Reloaded art.
- Fixed oversized ammo icons covering magazines on the magazine HUD when ammo has HD icons (for example Kos' GRIP).
- Fixed HD magazine icons drawn too large in crafting, ammo choice and similar windows.
- Fixed a piece of another icon appearing under a magazine whose size another mod had changed, without HD Inventory Icons Framework.
- A failed HD integration now writes a line to the log.

## 1.0.0

- First stable release for `GAMMA.Mags.Reloaded-1.05`.
- Most full-sized magazine icons are 20% smaller. Selected extended variants retain extra length, and 5- and 10-round variants receive an additional 10% reduction.
- Footprints are capped at two cells per side. Every footprint already within that cap is kept.
- HD Inventory Icons Framework automatically selects the 2×-upscaled atlas. The standard atlas is available without the framework.

## 0.2.0

- Added an optional 2×-upscaled atlas that activates automatically with HD Inventory Icons Framework. The standard atlas remains available without the framework.
- Reduced the artwork for 5- and 10-round magazines by about 10% in both atlases, with the same inventory footprints.

## 0.1.0

- Reduced most full-sized magazine icons by 20% and adjusted selected related variants so they stay visually distinct.
- Reduced the long dimension of 11 three-cell magazines to two cells.
- Packaged the textures in a dedicated atlas and the inventory settings in a DLTX patch.
