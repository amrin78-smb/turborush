using System;
using System.IO;
using TurboRush.Audio;
using TurboRush.Track;
using UnityEditor;
using UnityEngine;

namespace TurboRush.EditorTools
{
    /// <summary>
    /// Imports the licensed CC0 music listed in <c>Art/Music/music.json</c> (menu track + one race track per
    /// TrackTheme). The .ogg files are copied into Assets/Audio/Music/Tracks and wired into the AudioLibrary with a mix
    /// level computed from each track's measured loudness. Missing tracks fall back to the generated loops.
    /// Rebuild the .ogg files with <c>Tools/Music/fetch_music.sh</c>.
    /// </summary>
    public static class MusicImport
    {
        public const string ManifestPath = "Art/Music/music.json";
        private const string SourceDir = "Art/Music/";
        private const string TrackDir = "Assets/Audio/Music/Tracks/";

        // Loudness targets (RMS × mix volume). The generated loops played at about 0.095 (menu) and 0.034 (race, under the
        // engine), which the owner heard on the Redmi A3; the race target is a little higher because real music masks less.
        public const float MenuTargetRms = 0.075f;
        public const float RaceTargetRms = 0.04f;

        [Serializable]
        public sealed class Entry
        {
            public string use, file, title, artist, license, page, url, sha256;
            public float rms;
        }

        [Serializable]
        public sealed class Manifest
        {
            public Entry[] tracks;
        }

        public static Manifest Load()
        {
            return File.Exists(ManifestPath) ? JsonUtility.FromJson<Manifest>(File.ReadAllText(ManifestPath)) : null;
        }

        public static float Volume(Entry e, bool menu)
        {
            return e.rms > 0f ? Mathf.Clamp01((menu ? MenuTargetRms : RaceTargetRms) / e.rms) : 0.35f;
        }

        public static void Apply(AudioLibrary lib)
        {
            int themes = Enum.GetValues(typeof(TrackTheme)).Length;
            lib.themeMusic = new MusicTrack[themes];
            Manifest m = Load();
            if (m == null || m.tracks == null) { Debug.LogWarning("[TR] No " + ManifestPath + ": using generated music"); return; }
            EditorAssets.EnsureFolder(TrackDir.TrimEnd('/'));
            foreach (Entry e in m.tracks)
            {
                if (e.license == null || !e.license.StartsWith("CC0", StringComparison.Ordinal))
                    throw new Exception($"Music '{e.title}' is not CC0 ({e.license}); only CC0 music may ship");
                string src = SourceDir + e.file;
                if (!File.Exists(src)) { Debug.LogWarning("[TR] Missing music file " + src + " (run Tools/Music/fetch_music.sh)"); continue; }
                string dst = TrackDir + e.file;
                if (!File.Exists(dst) || new FileInfo(dst).Length != new FileInfo(src).Length) File.Copy(src, dst, true);
                AudioClip clip = Import(dst);
                bool menu = e.use == "Menu";
                float vol = Volume(e, menu);
                if (menu) { lib.menuMusic = clip; lib.menuMusicVolume = vol; }
                else if (Enum.TryParse(e.use, out TrackTheme th)) lib.themeMusic[(int)th] = new MusicTrack { clip = clip, volume = vol };
                else throw new Exception($"Music '{e.title}': unknown use '{e.use}'");
                Debug.Log($"[TR] Music {e.use}: \"{e.title}\" by {e.artist} ({e.license}), {clip.length:0.0} s, volume {vol:0.00}");
            }
        }

        private static AudioClip Import(string path)
        {
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
            var imp = (AudioImporter)AssetImporter.GetAtPath(path);
            imp.forceToMono = false;
            imp.loadInBackground = true;
            AudioImporterSampleSettings s = imp.defaultSampleSettings;
            s.loadType = AudioClipLoadType.CompressedInMemory;
            s.compressionFormat = AudioCompressionFormat.Vorbis;
            s.quality = 0.4f;
            s.preloadAudioData = false;
            s.sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate;
            imp.defaultSampleSettings = s;
            imp.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<AudioClip>(path);
        }
    }
}
