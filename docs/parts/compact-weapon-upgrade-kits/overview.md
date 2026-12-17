# Compact Weapon Upgrade Kits

The standard DLTX sets the inventory footprint of 11 3×2 weapon kits to 2×2. Version 1.0.1 adds an optional HD atlas through the framework's `configs/icon_override/ico_*.ltx` include. Each HD entry maps four atlas units per side at fixed `inv_grid_scale = 2`. Both paths use a proportional resize with transparent padding.

The source art is provided by 3DSS for GAMMA. The kit definitions also use Boomsticks and Sharpsticks and GAMMA Immaculate Munitions Pack (GIMP) content from GAMMA. The local `G.A.M.M.A` profile has HD Inventory Icons Framework disabled and `v33 - going even crazier` has it enabled. Both resolve the same 11 source crops. The GAMMA main and dev2 manifests list the same 3DSS and GIMP archives. Expand confirmed the standard live build and the sharper 2×2 SR-1MP [RDS] icon work in game on 2026-12-05.

Packing order follows the standard DLTX entries. Standard tiles are 100×100 pixels with 99×66 artwork in a 512×512 DDS. HD tiles are 200×200 pixels with 198×132 artwork from a fresh upscale and edge sharpening of the original 150×100 crops in a 1024×1024 DDS. Both DDS files store straight RGBA without mipmaps. Keep original and modified art credits separate from any license for the patch configuration.
