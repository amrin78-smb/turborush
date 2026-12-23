# Car models (source art, imported into Unity by `CarBuilder`)

| # | Car | Made by | Body / wheel / LOD1 tris (total) | Size L×W×H (m) |
|---|-----|---------|----------------------------------|----------------|
| 1 | Blaze | Claude (`Tools/Blender/car_blaze.py`) | 5,516 / 412 / 792 (7,164) | 4.21 × 1.91 × 1.21 |
| 2 | Zoom | Claude (`Tools/Blender/car_zoom.py`) | 4,855 / 424 / 729 (6,551) | 4.00 × 1.91 × 1.54 |
| 3 | Sunny | Claude (`Tools/Blender/car_sunny.py`) | 5,258 / 412 / 832 (6,906) | 4.38 × 1.98 × 1.26 |
| 4 | Mint | Claude (`Tools/Blender/car_mint.py`) | 4,751 / 388 / 703 (6,303) | 4.14 × 1.96 × 1.32 |
| 5 | Grape | Claude (`Tools/Blender/car_grape.py`) | 4,984 / 412 / 712 (6,632) | 4.08 × 1.97 × 1.62 |
| 6 | Tango | Claude (`Tools/Blender/car_tango.py`) | 5,024 / 424 / 744 (6,720) | 4.08 × 1.91 × 1.45 |
| 7 | Frost | Claude (`Tools/Blender/car_frost.py`) | 4,052 / 460 / 768 (5,892) | 4.35 × 1.92 × 1.16 |
| 8 | Bolt | Claude (`Tools/Blender/car_bolt.py`) | 4,912 / 388 / 792 (6,464) | 4.42 × 2.00 × 1.21 |

All eight are "premium toy" models built with `Tools/Blender/toykit.py`:
- **Body:** smooth parametric body and bubble cabin.
- **Decals:** ray-cast so they hug the body.
- **Lights and wheels:** lamps with bezels, and spoked toy wheels.

Each car follows its brief in `Docs/ArtBriefs/KimiCarPrompts/`. The earlier Kimi models are kept as `Art/Cars/<car>/car_<car>_kimi_v1.py`.

To render a 4-view check sheet: `blender -b Art/Cars/<car>/Car_<car>.blend -P Tools/Blender/car_views.py -- out.png`.
