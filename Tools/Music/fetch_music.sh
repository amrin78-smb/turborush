#!/usr/bin/env bash
# Downloads the CC0 tracks listed in Art/Music/music.json, checks each original's SHA-256, then trims silence,
# encodes OGG Vorbis and records the loudness (prepare_music.py, run in Blender). Needs network; the game does not.
set -euo pipefail
cd "$(dirname "$0")/../.."
dl=$(mktemp -d)
trap 'rm -rf "$dl"' EXIT
python3 - "$dl" <<'PY'
import json, sys, hashlib, urllib.request, os
dl = sys.argv[1]
for t in json.load(open("Art/Music/music.json"))["tracks"]:
    assert t["license"].startswith("CC0"), t
    data = urllib.request.urlopen(urllib.request.Request(t["url"], headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
    h = hashlib.sha256(data).hexdigest()
    if h != t["sha256"]: sys.exit(f"SHA-256 mismatch for {t['title']}: {h}")
    open(os.path.join(dl, t["file"] + ".src"), "wb").write(data)
    print("ok", t["title"], len(data), "bytes")
PY
blender -b --factory-startup -P Tools/Music/prepare_music.py -- "$dl" 2>&1 | grep -E "^(TRACK|ERROR)"
