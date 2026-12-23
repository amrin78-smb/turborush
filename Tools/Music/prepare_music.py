# Blender (aud) helper for fetch_music.sh: trims leading/trailing silence so loops are seamless, writes
# Art/Music/<file> as 44.1 kHz stereo OGG Vorbis 160 kbps, and stores the trimmed track's RMS in music.json.
import aud, json, os, sys
import numpy as np

src_dir = sys.argv[sys.argv.index("--") + 1]
manifest = "Art/Music/music.json"
doc = json.load(open(manifest))
for t in doc["tracks"]:
    snd = aud.Sound(os.path.join(src_dir, t["file"] + ".src")).resample(44100, True)
    a = np.asarray(snd.data())
    loud = np.nonzero(np.abs(a).max(axis=1) > 1e-3)[0]
    start, end = loud[0] / 44100.0, (loud[-1] + 1) / 44100.0
    out = os.path.join("Art/Music", t["file"])
    snd.limit(start, end).write(out, 44100, aud.CHANNELS_STEREO, aud.FORMAT_FLOAT32, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 160000, 16384)
    seg = a[loud[0]:loud[-1] + 1].mean(axis=1)
    t["rms"] = round(float(np.sqrt(np.mean(seg ** 2))), 4)
    print(f"TRACK {t['use']:8s} {t['title']:28s} {end - start:6.1f}s trimmed {start * 1000:.0f}/{(len(a) / 44100.0 - end) * 1000:.0f} ms rms {t['rms']} -> {out}")
json.dump(doc, open(manifest, "w"), indent=2)
open(manifest, "a").write("\n")
