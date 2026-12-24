# Build validation

Evidence files: `Docs/validation/`. Labels: **Verified in Android build**, **Verified in automated test**,
**Verified in Linux player**, **Pending physical-device validation**.

## Release candidate 0.1.0 (versionCode 1): `Builds/Android/TurboRush3D.apk`
Built 2026-11-09 with Unity 6000.3.27f2 (`Tools/build_android.sh release`), 50.6 MB, SHA-256 in `RC_0.1.0_release_apk.sha256`.
Full log: `Docs/validation/RC_0.1.0_release_apk.txt`.

| Check | Command | Result |
|---|---|---|
| Both ABIs | `aapt dump badging TurboRush3D.apk \| grep native-code` | `native-code: 'arm64-v8a' 'armeabi-v7a'`: **PASS** |
| PowerVR Vulkan deny filter packaged | `unzip` `assets/bin/Data/*` then `grep -rlaF '.*PowerVR.*'` (also `BuildValidator`, 184 files scanned) | found in `assets/bin/Data/globalgamemanagers.assets.split5`: **PASS** |
| Graphics APIs / filter configured | `AndroidBuildGuard` pre-build check | `apis=Vulkan,OpenGLES3`, filter `Assets/Settings/VulkanDeviceFilters.asset` (`deviceName: .*PowerVR.*`): **PASS** |
| Scripting backend | pre-build check | IL2CPP: **PASS** |
| Orientation | `aapt dump xmltree … AndroidManifest.xml` | `screenOrientation=0xb` (userLandscape): **PASS** |
| Offline | `aapt dump badging` | no INTERNET; only `VIBRATE`: **PASS** |
| SDK levels | `aapt dump badging` | min 25, target 36 |

### API note (Unity 6000.3.27f2)
The brief's reference pattern compiles unchanged in 6000.3.27f2: `PlayerSettings.SetUseDefaultGraphicsAPIs`,
`SetGraphicsAPIs(BuildTarget.Android, {Vulkan, OpenGLES3})`, `new VulkanDeviceFilterLists { vulkanDeviceDenyFilters = … }`,
and `PlayerSettings.Android.androidVulkanDeviceFilterListAsset`. The asset is saved with `AssetDatabase.CreateAsset` and
serialises as `m_VulkanDenyFilterList: - deviceName: .*PowerVR.*`.

## M0 development APK (platform probe, empty scene)
`Docs/validation/M0_dev_apk.txt` covered both ABIs and the filter in `globalgamemanagers.assets.split5`. It **PASSED**.
That APK predates gameplay; rebuild it with `Tools/build_android.sh` before profiling. The fix to set
`EditorUserBuildSettings.development` came after it, so new development builds keep INTERNET for the profiler.

## Automated tests (Editor, batch)
| Suite | Result | File |
|---|---|---|
| EditMode | 36/36 passed | `Docs/validation/editmode-results.xml` |
| PlayMode | 3/3 passed | `Docs/validation/playmode-results.xml` |

## Linux test player autopilot (software GL under xvfb; FPS is NOT representative of phones)
All runs **PASS** (menu → garage → tracks → settings → race → pause/resume → finish → results → restart → menu, no errors).
Reports: `Docs/validation/autopilot_reports.txt`.

| Resolution | Aspect | Canvas match | Notch simulation | Result |
|---|---|---|---|---|
| 1920×1080 | 16:9 | height | – | PASS (Skyway, Desert, Coastal) |
| 2400×1080 | 20:9 | height | 90 px left/right inset | PASS |
| 1920×1200 | 16:10 | width | – | PASS |
| 2048×1536 | 4:3 | width | – | PASS |

Screenshots: `Docs/screenshots/` (contact sheet: `layout_contact_sheet.png`).

## Redmi A3 physical device
**Pending physical-device validation.** No device was attached to the build machine.
Second-launch regression, FPS, thermals, selected graphics API: follow `Docs/REDMI_A3_TEST_CHECKLIST.md` and record the results here.

## 0.7.0 (versionCode 12), on-screen controls and Auto Go setting: release APK, 2026-12-24
`Tools/verify_apk.sh` **PASS** (`Docs/validation/RC_0.7.0_release_apk.txt`): `arm64-v8a` + `armeabi-v7a`, PowerVR filter packaged,
landscape, no INTERNET. Size 59,217,867 bytes · SHA-256 `18a5048c3cf623d11e250b1644d7e4220078140798a52a3f6d1441425c160461`.

| Check | Result |
|---|---|
| EditMode / PlayMode tests | 73/73 (5 new: Auto Go save default/migration, touch zones ×2, pedal coast, default throttle) and 3/3 passed |
| Linux autopilot, Auto Go on | Hilltop 1920×1080: PASS, 0 errors; arrows shown, no pedal (`Docs/screenshots/m13_controls_autogo_on.png`) |
| Linux autopilot, Auto Go off (`TR_PEDAL=1`) | Desert 1920×1080 and 2400×1080 with 90 px insets: PASS, 0 errors; pedal shown; pedal released 2 s of race time → 118→95 and 93→70 km/h (coasts, never stops dead) (`m13_controls_pedal*.png`) |
| Redmi A3: real touches (two thumbs: steer + pedal), button sizes, close and relaunch keeps the setting | **Pending physical-device validation** |

## 0.6.2 (versionCode 11), textured scenery: release APK, 2026-12-23
`Tools/verify_apk.sh` **PASS** (`Docs/validation/RC_0.6.2_release_apk.txt`): `arm64-v8a` + `armeabi-v7a`, PowerVR filter packaged,
landscape, no INTERNET. Size 59,209,829 bytes · SHA-256 `29526bd1a868a3d33b8fd1582daeadca9de6813370cfe4e9bdb3da45eb6ed973`.

| Check | Result |
|---|---|
| EditMode / PlayMode tests | 68/68 and 3/3 passed |
| Low-preset geometry per track (`SceneryBudgetTests`) | 61k–100k triangles (unchanged); +1 renderer on tracks with mountains |
| Linux autopilot 1920×1080 | Hilltop/High, Skyway/High, Desert/High, Coastal/Low, Hilltop/Low: PASS, 0 errors (`Docs/screenshots/m12e_*.png`) |
| Redmi A3: look and FPS (ground now samples its texture twice) | **Pending physical-device validation** |

## 0.6.1 (versionCode 10), smooth background scenery: release APK, 2026-12-23
`Tools/verify_apk.sh` **PASS** (`Docs/validation/RC_0.6.1_release_apk.txt`): `arm64-v8a` + `armeabi-v7a`, PowerVR filter packaged,
landscape, no INTERNET. Size 59,064,593 bytes · SHA-256 `0d464e53345b67cbf3cde608cdbe82080547a07297448b58c07f4843007333f7`.

| Check | Result |
|---|---|
| Props (`props.py`) | all within budget; rocks 320 tris smooth (budget raised 100 → 340, `PropModelTests` updated) |
| EditMode / PlayMode tests | 68/68 and 3/3 passed |
| Low-preset geometry per track (`SceneryBudgetTests`) | 61k–100k triangles (was 46k–85k), budget 120k; renderers unchanged |
| Linux autopilot 1920×1080 | Hilltop/High, Desert/High, Skyway/High, Hilltop/Low, Desert/Low: PASS, 0 errors (`Docs/screenshots/m12d_*.png`) |
| Redmi A3: look and FPS | **Pending physical-device validation** |

## 0.6.0 (versionCode 9), premium-toy car line-up: release APK, 2026-12-23
`Tools/verify_apk.sh` **PASS** (`Docs/validation/RC_0.6.0_release_apk.txt`): `arm64-v8a` + `armeabi-v7a`, PowerVR filter packaged,
landscape, no INTERNET. Size 59,040,581 bytes · SHA-256 `1c6aa79e444a7e9bf25b47724d2aba1e400c9859fb680f0b8b7e7df3cef83d2e`.

| Check | Result |
|---|---|
| Car FBX spec (`check_car_fbx.py`, detailed budget for all 8) | all PASS; totals 5,892–7,164 tris, LOD1 703–832 |
| EditMode / PlayMode tests | 68/68 and 3/3 passed |
| Linux autopilot, Hilltop Hops / Low 1920×1080 | PASS, 0 errors (`Docs/screenshots/m12_all_cars_grid.png`); line-up render `m12_cars_in_engine.png` |
| Redmi A3: look and FPS with 6 detailed cars on the grid | **Pending physical-device validation** |

## 0.5.0 (versionCode 8), music + scenery graphics: release APK, 2026-12-23
`Tools/verify_apk.sh` **PASS** (`Docs/validation/RC_0.5.0_release_apk.txt`): `arm64-v8a` + `armeabi-v7a`, PowerVR filter packaged,
landscape, no INTERNET. Size 58,695,801 bytes · SHA-256 `ea4ebd90943f0d41666ad06e7339f5f342e1a65037d5f34260add3635f0e9d3b`.

| Check | Result |
|---|---|
| EditMode / PlayMode tests | 68/68 and 3/3 passed (new: CC0 music, props ×4, Low-preset scenery budget) |
| Linux autopilot 1920×1080 | Hilltop/High, Skyway/Low, Desert/High, Coastal/Low: PASS, 0 errors (`Docs/screenshots/m12_*.png`) |
| High-only shadows | Confirmed in an editor render of Coastal (gantry shadow on the road) and the Linux garage (car shadow on the turntable) |
| Low-preset geometry per track | 46k–85k triangles (was 39k–66k), +1 draw call (`SceneryBudgetTests`) |
| Redmi A3: look, FPS, music levels | Owner report (informal, 2026-12-23): "Have tested all ok". No FPS numbers recorded |

## 0.4.1 (versionCode 7), premium-toy Blaze: release APK, 2026-12-22
`Tools/verify_apk.sh` **PASS** (`Docs/validation/RC_0.4.1_release_apk.txt`): `arm64-v8a` + `armeabi-v7a`, PowerVR filter packaged,
landscape, no INTERNET. Size 54,571,411 bytes · SHA-256 `d06eccc8c4263b3f807c9cb39e3374c6f578b69dec6560782620fc721d61d792`.

| Check | Result |
|---|---|
| Car FBX spec (`check_car_fbx.py`) | all 8 PASS; Blaze 7,164 tris (detailed budget 7,400), LOD1 792 |
| EditMode / PlayMode tests | 62/62 and 3/3 passed |
| Linux autopilot | Skyway and Coastal 1920×1080: PASS, 0 errors (`Docs/screenshots/m12_blaze_garage.png`, `m12_blaze_grid.png`) |
| Redmi A3 | Owner report (informal, 2026-12-23): tested, "looks good". No FPS numbers recorded: **Pending physical-device validation** for FPS |

## 0.4.0 (versionCode 6), M11 power-ups and difficulty: release APK, 2026-11-10
`Tools/verify_apk.sh` **PASS** (`Docs/validation/RC_0.4.0_release_apk.txt`): `arm64-v8a` + `armeabi-v7a`, PowerVR filter packaged,
landscape, VIBRATE only (no INTERNET). Size 54,392,839 bytes · SHA-256 `b3b13af6285de1a43ede3222f9aa5d3cec450ba92c345b1f65981d40055ff93f`.

| Check | Result |
|---|---|
| EditMode / PlayMode tests | 62/62 and 3/3 passed (`Docs/validation/*-results.xml`) |
| Balance (scripted skilled driver, all tracks × difficulties) | Easy: 1st on 4/4 tracks. Normal: 1st–2nd (wins 2/4 with power-ups). Hard: 1st–4th (wins 1/4). `balance_report_0.4.0.csv` |
| Linux autopilot | Hilltop Hops / Normal 1920×1080: PASS, 1st. Skyway / Hard 2400×1080 + 90 px inset: PASS, 4th. Coastal / Easy 2048×1536: PASS, 1st. Power-ups collected in every run, 0 errors (`autopilot_reports_m11.txt`) |
| Redmi A3: power-up effects FPS (additive bubble/flames), feel of the difficulty levels | **Pending physical-device validation** |

## 0.3.2 (versionCode 5): louder engine, release APK, 2026-11-10
`Tools/verify_apk.sh` **PASS** (`Docs/validation/RC_0.3.2_release_apk.txt`): `arm64-v8a` + `armeabi-v7a`, PowerVR filter packaged,
landscape, VIBRATE only (no INTERNET). Size 54,307,909 bytes · SHA-256 `930498db4cfba3dd04f83d5f9dc42c0aca7bba875fcece14eda85c20a2d5f53a`.
Tests: EditMode 51/51, PlayMode 3/3 (`Docs/validation/*-results.xml`). Engine loop measured in the editor: RMS 0.620, peak 0.837
(old loop RMS about 0.16). Whether the new level sounds right on the Redmi A3: **Pending physical-device validation**.

Owner report on 0.3.1 (informal, 2026-11-10): installed on the Redmi A3, "works fine, very smooth play"; engine too soft (fixed above).
No FPS or thermal numbers were recorded, so the checklist items stay open.

## 0.3.1 (versionCode 4): app icon and splash, release APK, 2026-11-10
Same checks as 0.3.0, all **PASS** (`Docs/validation/RC_0.3.1_release_apk.txt`): both ABIs, PowerVR filter, landscape, no INTERNET.
Size 54,307,889 bytes · SHA-256 `88cfb1853fd52da408a7d761c272cc9d3484a562e098a0b52dd940eef1cc8228`. The APK's launcher icon is an adaptive icon XML; the packaged 432 px background,
432 px transparent foreground and 192 px legacy PNGs were extracted from the APK and checked visually (new car icon, not Unity's).
Tests were not re-run: only editor tooling and Player settings changed (no runtime code).
How the icon and splash look on the Redmi A3 launcher: **Pending physical-device validation**.

## 0.3.0 (versionCode 3), M7: release APK, 2026-11-10
Built with `Tools/build_android.sh release` (3 min 36 s). Evidence: `Docs/validation/RC_0.3.0_release_apk.txt`.

| Check | Result |
|---|---|
| `aapt dump badging … \| grep native-code` | `native-code: 'arm64-v8a' 'armeabi-v7a'` **PASS** |
| PowerVR filter `.*PowerVR.*` in `assets/bin/Data/` | found in `globalgamemanagers.assets.split5` **PASS** |
| Package / version | `com.studio.turborush3d`, versionName 0.3.0, versionCode 3, min SDK 25, target 36 |
| Orientation | `screenOrientation 0xb` (landscape) **PASS** |
| Permissions | VIBRATE only, no INTERNET **PASS** |
| Size / SHA-256 | 53,586,879 bytes (51.1 MB) · `0d75da14fcb73e2d7ffa11dc9cba44834b702b24312989a6ddd60b6699b4b9dc` |
| EditMode / PlayMode tests | 50/50 and 3/3 passed (`Docs/validation/*-results.xml`) |
| Car models | all 8 FBX pass `check_car_fbx.py`; in-game triangles 1,492–3,500 per car (LOD0), LOD1 528–648 |
| Linux autopilot | Hilltop Hops full race at 1920×1080 PASS with the new cars (4 take-offs, 4 landings, player 1st in 76.0 s, 0 errors) (`Docs/validation/autopilot_report_m7_hills.txt`) |
| Redmi A3 install, relaunch regression, FPS with the new cars | **Pending physical-device validation** |

## 0.2.0 (versionCode 2), M9: release APK, 2026-11-10
Built with `Tools/build_android.sh release` (incremental IL2CPP, 4 min 37 s). Evidence: `Docs/validation/RC_0.2.0_release_apk.txt`.

| Check | Result |
|---|---|
| `aapt dump badging … \| grep native-code` | `native-code: 'arm64-v8a' 'armeabi-v7a'` **PASS** |
| PowerVR filter `.*PowerVR.*` in `assets/bin/Data/` | found in `globalgamemanagers.assets.split5` **PASS** |
| Package / version | `com.studio.turborush3d`, versionName 0.2.0, versionCode 2, min SDK 25, target 36 |
| Orientation | `screenOrientation 0xb` (landscape) **PASS** |
| Permissions | VIBRATE only, no INTERNET **PASS** |
| Size / SHA-256 | 53,181,709 bytes (50.7 MB) · `2a172b7a100d7c61434bbb8923930573efb2325b7e52302d0a65ed4416fca62f` |
| EditMode / PlayMode tests | 46/46 and 3/3 recorded, but that run predates the sub-step change; one jump test failed afterwards (test-only bug, fixed in 0.3.0) |
| Linux autopilot | Hilltop Hops full race at 1920×1080 PASS (4 take-offs, 4 landings, longest air 0.67 s, max height 1.17 m); fast runs at 2048×1536, 2400×1080 + 90 px inset and 1920×1200 PASS (`Docs/validation/autopilot_reports_m9.txt`) |
| Redmi A3 install, relaunch regression, FPS | **Pending physical-device validation** |
