# Changelog

## 0.7.0 (versionCode 12) — 2026-12-24: on-screen controls and Auto Go
- **Steering buttons on screen**: big see-through ◀ ▶ buttons that light up while pressed. The touch areas are still the
  big screen zones, so a slightly missed press still steers.
- **Auto Go setting** (Settings → Auto Go, **ON** by default; old saves load as ON):
  - **ON**: the car speeds up by itself, exactly as before. ◀ bottom-left, ▶ bottom-right.
  - **OFF**: a gas pedal appears bottom-right and ◀ ▶ move bottom-left (left quarter / second quarter of the screen; the whole
    right half is the pedal). Hold the pedal to go; let go and the car coasts down gently (3.5 m/s², no brake, never reverses).
    Steering and the pedal work at the same time with two thumbs. A stopped car is not "stuck"-respawned while the pedal is up.
  - Keyboard (desktop): Up/W is the pedal.
- The first race in each mode shows a hint for its controls. The speed readout moves up above the bottom-right button.
- Test players: `TR_PEDAL=1 Tools/autopilot.sh` races with Auto Go off and checks the pedal and the coast.

## 0.6.2 (versionCode 11) — 2026-12-23: textured scenery
- **Ground**: a stronger grass detail texture (clumps, tufts, blade strokes, clover flecks) plus a second, large-scale
  sample of the same texture (new `_Macro` option in `TR_VertexLit`) that breaks up the 5 m tiling with ~80 m patches.
  Desert Dash gets its own rippled sand texture.
- **Mountains**: rock texture mapped round each range (160 m tiles): soft gullies and patchy slopes on the green and
  snowy ranges, sharp cliff gullies with strata on the desert mesas (`TR_Mountain`, `TR_MountainMesa`).
- **Props** (trees, rocks, houses, cacti): a mottled detail texture via world-space box-projected UVs (`TR_Props`).
- All detail maps are generated grey tiles normalised to a mean of 0.9, so track colours stay the same on average.
  Triangles unchanged; one more draw call on tracks with mountains (the ranges are now their own mesh).

## 0.6.1 (versionCode 10) — 2026-12-23: smooth mountains and background scenery
- **Mountains**: the 34 separate six-sided pyramids are replaced by two continuous, smooth-shaded ranges round each track
  (a tall far range and lower foothills in front, tinted towards the grass). Ridge lines come from overlapping rounded peaks
  plus gentle noise, so there are no gaps or facets. Snow caps sit above a soft, uneven snow line on the tall peaks (lower on
  Skyway). Desert Dash gets flat-topped sandstone mesas with soft banding instead of faceted buttes.
- **Clouds**: smooth puffs with flat bases and a rounded crown, in place of the faceted blobs.
- **Rocks**: the Blender boulders are smooth-shaded and rounder (320 triangles, was 80 faceted), most visible in the desert.
- New `MeshKit.Surface` (smooth shared-vertex grid) and `MeshKit.Ellipsoid`. Low-preset geometry per track is now about
  61k–100k triangles (budget 120k); draw calls unchanged (mountains and clouds stay in the one far-scenery mesh).

## 0.6.0 (versionCode 9) — 2026-12-23: all cars rebuilt as premium toys
- **Zoom, Sunny, Mint, Grape, Tango, Frost and Bolt** now get the Blaze treatment: smooth rounded bodies, shiny clear-coat paint
  with sky reflections, chrome, door mirrors, proper lamps and spoked wheels. Each keeps its own look from its brief:

  | Car | Look |
  |---|---|
  | Zoom | Egg-shaped bubble hatch with a yellow roof light bar, spoiler and waist stripe. |
  | Sunny | Muscle coupe with a bonnet scoop, black roof and stripes, two pairs of headlights, a three-part tail bar and a ducktail. |
  | Mint | Smooth electric car with a glass roof framed by white rails, two-tone doors, thin light strips and aero disc wheels. |
  | Grape | Open buggy with a pink roll cage, pink arch trims, seats, spot lamps, nerf bars and a spare wheel. |
  | Tango | Rally hatch with four spot lamps, a roof scoop and white spoiler, door roundels, mud flaps and white 6-spoke wheels. |
  | Frost | Low arrow concept car with a glass jet canopy, blue fins and wing, headlight blades, a diffuser with strakes and turbine hubs. |
  | Bolt | Hyper-racer with pontoon fenders, a swan-neck twin wing, cyan glow lines, lightning-bolt decals and Y-spoke hubs. |

- New shared kit `Tools/Blender/toykit.py` (Blaze now uses it too, unchanged at 7,164 triangles) and a 4-view check renderer
  `Tools/Blender/car_views.py`. All 8 pass `check_car_fbx.py` with the detailed budget: 5,892–7,164 triangles, LOD1 703–832.
- The distant LOD1 models keep the same low budget (under 900 triangles).

## 0.5.0 (versionCode 8) — 2026-12-23: music, Blender scenery and better graphics
- **Music (CC0, free to use, no credit needed)**: Komiku's "Poupi's Theme" in the menus and a different race track for each
  track: Skyway "Run against the universe", Desert "The Challenge", Coastal "Surfing", Hilltop "Cat Race Challenge".
  The source, SHA-256 and licence of each track are in `Art/Music/music.json`, and `Tools/Music/fetch_music.sh` rebuilds the files.
  Levels are set from each track's measured loudness, so the music sits under the engine. Only CC0 music may be added; a test enforces it.
- **Blender scenery props** (`Tools/Blender/props.py`): 3 round trees, 2 pines, 2 palms, 2 cacti, 3 rocks, bushes, a cottage,
  a two-storey house, a beach hut on stilts, a windmill and a new start gantry with start lights. The props use the track
  palette (one model fits every theme) and merge into the existing chunks, so there are no extra draw calls.
- **Baked ambient occlusion** in the prop colours (Cycles), plus soft contact shadows under trees, houses and windmills (one merged mesh).
- **Terrain, sky and fog**:
  - **Terrain:** smooth-shaded rolling ground with varied colour, a soft sandy shoreline and a fine detail texture.
  - **Road:** new asphalt (512×1024) with aggregate, tone patches, polished wheel tracks, faint sealed cracks and worn paint.
  - **Sky:** deeper colour overhead, a hazy horizon, and a sun disc with a halo.
  - **Fog:** brightens and warms towards the sun.
- **High graphics only** (the Redmi A3 runs Low, unchanged): crisp sun shadows from cars, props, barriers and the gantry,
  plus bloom on bright lights, neutral tonemapping, slightly richer colour and a soft vignette.
- Low-preset geometry per track: Coastal 39k → 58k triangles, Hilltop 39k → 58k, Desert 39k → 46k, Skyway 66k → 85k
  (`SceneryBudgetTests`, cap 120k). Draw calls +1 (the contact-shadow mesh).
- Tests: 68 EditMode (6 new: music licence, props ×4, scenery budget) + 3 PlayMode.

## 0.4.1 (versionCode 7) — 2026-12-23: premium-toy Blaze and car shadows
- **Blaze rebuilt** as a smooth "premium toy" car (`Tools/Blender/car_blaze.py`, replaces the Kimi model, kept as `Art/Cars/blaze/car_blaze_kimi_v1.py`):
  rounded body with wheel arches, bubble cabin, round headlight "eyes", a chrome-trimmed smiling grille, mirrors, stripes, white skirts,
  round tail lights, wing, twin exhausts, and 5-spoke chrome wheels with rounded tyres. 7,164 triangles (LOD1 792, unchanged).
- **Shiny paint** (`TurboRush/CarPaint` shader, for cars marked `detailedModel`): smooth normals, clear coat with a Fresnel reflection of each
  track's sky, a sharp sun highlight, chrome finish for rims and exhausts.
- **Car-shaped soft shadows for all 8 cars**: a rounded body shadow plus a darker patch under each tyre (replaces the single blob).
- The launcher icon and splash are re-rendered from the new Blaze.
- Budgets: "standard" cars keep 3,700 triangles; "detailed" cars may use 7,400 (`CarBudget`, `carkit.BUDGETS`).
- Owner tested on the Redmi A3 (2026-12-23): "looks good".

## 0.4.0 (versionCode 6) — 2026-11-10, M11: power-ups and difficulty
- **Power-ups** (drive through them, no button, so the one-finger controls stay):
  - **Turbo** (yellow lightning bolt): 2.6 s at up to 130 % of top speed, with exhaust flames and a small camera widening.
  - **Shield** (blue crest): 6 s in a glowing bubble. Bumps and barrier scrapes do not slow you, and a shielded car nudges the car ahead aside.
  - **Boost pads** (glowing blue strips with yellow chevrons on the road): a 1.3 s burst to 122 %.
  - Every track has 3 rows of floating power-ups (8 pickups) and 2–3 boost pads at fixed spots, the same in every race (predictable, as the GDD asks).
  - Pickups are personal: a power-up another car takes is still there for you, so the cars ahead cannot starve the player who starts last.
- **Difficulty** (Easy / Normal / Hard buttons on the Tracks screen; saved; new and existing saves start on **Normal**):
  - Easy is the original field.
  - Normal: AI about 4.5 % faster, weaker catch-up slowdown, and the AI goes for power-ups more often.
  - Hard: AI about 6.5 % faster, leaders never slow down for you, and the AI goes for most power-ups.
- HUD chips show the active power-up with a bar that runs down, plus "TURBO!" / "SHIELD!" banners, new sounds and short vibrations.
  The results screen shows the difficulty.
- Balance check: a scripted skilled driver races every track at every difficulty (`BalanceEasyIsWinnableAndHardIsHarder`).
  It wins every track on Easy, places 1st–2nd on Normal (wins 2 of 4 tracks with power-ups) and 1st–4th on Hard (wins 1 of 4).
  Results: `Docs/validation/balance_report_0.4.0.csv`.
- Validator: power-ups must be on the lap, clear of the start grid and of every ramp. Tests: 62 EditMode (11 new) + 3 PlayMode.

## 0.3.2 (versionCode 5) — 2026-11-10: louder engine
- Owner feedback from the Redmi A3 (0.3.1): plays fine and smoothly, but the engine was too soft.
- The engine loop was almost all below 300 Hz, which phone speakers barely play. `AudioSynth` now builds it from 12 harmonics with
  gentle saturation (still a smooth 1 s loop). Overall level about 4× the old loop, mix level 0.45 → 0.7, idle floor 55 % → 70 %.
- New test `EngineLoopIsAudibleOnAPhoneSpeaker` (level, upper-harmonic content, no clipping, smooth loop seam).

## 0.3.1 (versionCode 4) — 2026-11-10: app icon and splash logo
- **Launcher icon**: Blaze rendered in-engine (front 3/4, friendly headlight "eyes") on a bright blue background with speed lines.
  Android adaptive icon (background + transparent foreground inside the safe zone), round and legacy icons (`AppIconBuilder`).
- **Splash screen**: the game logo (Blaze + "TURBO RUSH 3D" in the menu font and colours) on the game blue, then Unity's logo.
- `Tools/setup.sh` builds both in a separate Unity run after setup and fails if a render comes out empty.
  Previews: `Docs/screenshots/app_icon.png`, `Docs/screenshots/splash_preview.png`.

## 0.3.0 (versionCode 3) — 2026-11-10, M7: proper 3D car models
- **8 new original car models** made in Blender 5.2 (`Art/Cars/`): Blaze, Zoom, Sunny and Mint by Kimi from the art-brief prompts;
  Grape (buggy), Tango (rally hatch), Frost (concept car) and Bolt (hyper-racer) built by script (`Tools/Blender/carkit.py`, `car_*.py`).
- `Tools/Blender/check_car_fbx.py` checks any car FBX against the brief: names, hierarchy, triangle budget, per-car size limits,
  wheel pivots and radius, ground contact, front direction and material names. All 8 pass.
- `CarBuilder` now imports the FBX files (copied by `Tools/setup.sh`) and converts every material slot into the game's one-material
  vertex-colour format: Paint takes the car's paint colour, Accent and the fixed slots use the brief colours, lights and Glow glow.
  It derives the importer's turn/mirror from the wheel names, so every car faces +Z with its left at −X.
- Prefabs: Body with four wheel transforms and a LODGroup (Body_LOD1 for distant cars, ≤ 900 triangles).
  `RacerView` spins the wheels with the distance travelled and steers the front wheels (22° at full steer); respawn flicker covers every renderer.
- Validator: 4 wheels, 2-level LOD, ≤ 3,700 triangles per car. Tests: 50 EditMode (4 new car-model tests) + 3 PlayMode.
- `Tools/Turbo Rush/Render Car Lineup` renders all cars in-engine (`Docs/screenshots/m7_cars_in_engine.png`).
- Fix (test only): `ShippedJumpsAreOnStraightsAndAITakesThemCleanly` stepped at 1/30 s and missed landings that happen in the first
  of two sub-steps; it now steps at `RaceSimulation.MaxSubStep`. The 0.2.0 record of 46/46 predates the sub-step change.

## 0.2.0 (versionCode 2) — 2026-11-10, M9: slopes, jumps and a fourth track
- **Hilltop Hops** (unlock at 6 ★): 1503 m rolling-hills loop with 17 m of climb, an S-bend over the top, windmills, and two jumps.
- **Jumps**: `JumpRamp` data on `TrackDefinition`. Cars ride up the ramp and fly a ballistic arc from the lip (`RaceTuning`: gravity 14 m/s²,
  35 % steering in the air, 98.5 % speed kept on landing). Airborne cars do not collide with cars below. Jump and landing sounds,
  a landing vibration, and a "BIG JUMP!" banner for long jumps. The car pitches with its flight path and its shadow stays on the road.
- **Slopes** now matter: the target speed drops a little uphill and rises a little downhill (`slopeSpeedEffect`, same for every car).
- The race simulation splits slow frames into ≤ 1/60 s sub-steps, so jumps and contacts behave the same at any frame rate.
- Track-select cards shrink to fit four tracks at every aspect ratio. Track previews mark the jumps.
- Validator: jumps must be in range and on straight road from the ramp to 60 m past the lip.
- Tests: 46 EditMode (10 new: ramp profile, take-off and landing, slow hop, shoulder bypass, air steering, no contact when flying over,
  respawn clears air state, slopes, AI flies every shipped jump) + 3 PlayMode.
- Kimi/Blender prompts for 8 original car models (`Docs/ArtBriefs/`, generator `Tools/gen_kimi_car_prompts.py`).

## 0.1.0 (versionCode 1) — 2026-11-09, first release candidate

### M0: Audit and platform foundation
- New Unity 6000.3.27f2 URP project with a lean package manifest (no analytics, ads, IAP or networking packages).
- `ProjectConfigurator`: landscape only, IL2CPP, ARMv7 + ARM64, min SDK 25, Vulkan then GLES3, and a `VulkanDeviceFilterLists`
  asset (`Assets/Settings/VulkanDeviceFilters.asset`) denying `.*PowerVR.*`. Applied before every Android build by `AndroidBuildGuard`,
  which fails the build if any setting is wrong.
- `BuildScript` menu items, `BuildValidator` (aapt ABI check + scan of `assets/bin/Data/` for the filter), `Tools/verify_apk.sh`.
- `SafeAreaFitter` and `AdaptiveCanvasScaler` (width-match below 16:9, height-match otherwise).
- Release builds strip the INTERNET permission.

### M1–M2: Driving prototype and race loop
- Arc-length `TrackPath` sampler, shared `RacerMotor` (auto-acceleration, smoothed steering, corner drift, surface slowdown, barriers).
- `RaceSimulation`: grid, AI lanes/overtaking/catch-up, car contacts, checkpoints, laps, recovery/respawn, finish order, stable positions.
- `GameStateMachine` with legal-transition whitelist; `RaceManager` drives countdown, racing, pause, finishing, results and restart.
- Hold-to-steer touch input (multi-touch, pause-button blocker) and editor mouse/keyboard; chase camera.

### M3: Visuals and audio
- Runtime track builder: textured asphalt, curbs, verges, coloured barriers, safety fencing, decks and pillars, tunnels, chevrons,
  start gantry, checkpoint flags. Seeded scenery: ground, sea, mountains/mesas, clouds, trees, palms, cacti, rocks, houses.
- Original procedural cars (3 silhouettes × 8 colour schemes) with emissive lights and blob shadows.
- Custom URP shaders (vertex-lit, gradient sky, blob shadow). Synthesised engine, rumble, cues, UI sounds and two music loops.
- HUD (speed, position, lap, progress bar with every racer, pause), countdown/lap/overtake/finish pop-ups, first-race steering hint.

### M4: Menus and progression
- Main menu with turntable showroom, garage, track select with generated map previews, settings
  (music, sound, vibration, units, steering sensitivity, graphics quality).
- Versioned JSON save (atomic write, backup, corruption recovery, v1→v2 migration). Stars, bests, unlocks.
- Low/Medium/High quality presets; Auto picks Low on PowerVR/old Mali/old Adreno or ≤ 4 GB RAM.

### M5: Additional tracks
- Desert Dash and Coastal Loop, authored purely as `TrackDefinition` data.

### M6: QA
- 36 EditMode + 3 PlayMode tests (all passing). Linux autopilot play-through at 16:9, 20:9 (+notch), 16:10 and 4:3.
- Development and release APKs built and validated (both ABIs, PowerVR filter packaged).
- On-device Redmi A3 testing: **pending** (no device attached).
