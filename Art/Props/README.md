# Scenery props (Blender)

`Tools/Blender/props.py` builds every prop by script (Blender 5.x, headless) and writes `Props.fbx`, `Props.blend` and
`Props_preview.png` here. `Tools/setup.sh` copies the FBX into Unity, where `PropBuilder` converts it into the
`PropLibrary`. `SceneryBuilder` and `TrackBuilder` stamp the props into their merged chunk meshes at race load, so they
add no draw calls. The only extra draw call is one merged mesh of soft contact shadows under the props.

```
blender -b --factory-startup -P Tools/Blender/props.py     # PROPS_DRAFT=1 for a quick 16-sample bake
```

| Prop | Variants | Triangles | Notes |
|---|---|---|---|
| Round tree | 3 | 142–162 | lumpy smooth canopy (tint A = track foliage) |
| Pine | 2 | 74–92 | 3–4 jagged tiers |
| Palm | 2 | 264 | curved ringed trunk, 6 double-sided fronds, coconuts (Coastal) |
| Cactus | 2 | 154–218 | ribbed saguaro with arms and a pink flower (Desert) |
| Rock | 3 | 320 | smooth weathered boulder (tint A = track rock colour) |
| Bush | 1 | 120 | three lumps |
| House | cottage, two-storey | 310, 444 | windows, door, chimney / porch (tint A walls, tint B roof) |
| Beach hut | 1 | 310 | on stilts with a deck and a striped awning (Coastal) |
| Windmill | 1 | 340 | windows, gallery, cap, lattice sails |
| Start gantry | post + beam | 228 + 140 | start lights face the grid; the beam stretches across the road |

**Colours.** Each face corner has an RGBA colour. Alpha 1 means "multiply by the track's tint A", alpha 0.5 means
tint B, and alpha 0 means a fixed colour. This lets one tree model fit every theme's palette.

**Baked ambient occlusion.** Cycles bakes AO into the vertex colours, with a ground plane present so bases darken where
they meet the ground. Big walls are subdivided so the AO can form a gradient. Budgets are checked by the script and by
`PropModelTests`. The Low-preset totals per track are logged and capped by `SceneryBudgetTests`.
