# Music (CC0)

All shipped music is **CC0 1.0** (public domain dedication): no attribution or other obligations, nothing to show in-game.
Only CC0 tracks may be added (no CC-BY, CC-BY-SA or "free for non-commercial use"). `MusicImport` and the EditMode
test `LicensedMusicIsCC0AndCoversMenuAndEveryTheme` refuse anything else.

| Use | Track | Artist | Source |
|---|---|---|---|
| Menu | Poupi's Theme | Komiku (Loyalty Freak Music) | [Poupi's incredible adventures (OpenGameArt)](https://opengameart.org/content/poupis-incredible-adventures-full-album) |
| Skyway Circuit | Run against the universe | Komiku | same album |
| Desert Dash | The Challenge | Komiku | same album |
| Coastal Loop | Surfing | Komiku | same album |
| Hilltop Hops | Cat Race Challenge | Komiku | same album |

`music.json` records each original download URL and SHA-256. `Tools/Music/fetch_music.sh` re-downloads them, checks the
hashes, trims silence at the ends (so the loops are seamless) and writes the 160 kbps OGG files here. `Tools/setup.sh`
imports them (stereo Vorbis, quality 0.4) with a mix level set from each track's measured loudness.
Komiku is credited here as a courtesy; CC0 does not require it.
