using System;
using System.IO;
using NUnit.Framework;
using TurboRush.Audio;
using UnityEditor;
using TurboRush.Track;
using UnityEngine;

namespace TurboRush.Tests
{
    public class AudioMixTests
    {
        /// <summary>
        /// Owner feedback (0.3.1 on the Redmi A3): the engine was too soft. Phone speakers barely play anything
        /// below ~300 Hz, so the loop must be loud overall AND carry energy in the upper harmonics.
        /// </summary>
        [Test]
        public void EngineLoopIsAudibleOnAPhoneSpeaker()
        {
            var lib = AssetDatabase.LoadAssetAtPath<AudioLibrary>("Assets/ScriptableObjects/AudioLibrary.asset");
            Assert.NotNull(lib, "run setup first");
            Assert.NotNull(lib.engineLoop);
            Assert.GreaterOrEqual(lib.engineVolume, 0.65f, "engine mix level");

            var data = new float[lib.engineLoop.samples];
            Assert.IsTrue(lib.engineLoop.GetData(data, 0));
            double sum = 0, diff = 0;
            float peak = 0f;
            for (int i = 0; i < data.Length; i++)
            {
                sum += data[i] * data[i];
                peak = Mathf.Max(peak, Mathf.Abs(data[i]));
                float dd = data[i] - data[(i + data.Length - 1) % data.Length];
                diff += dd * dd;
            }
            float rms = Mathf.Sqrt((float)(sum / data.Length));
            // The first difference is a gentle high-pass (old 0.3.1 loop: 0.027, new: about 0.037); its RMS relative to the signal shows how much upper-harmonic content there is.
            float brightness = Mathf.Sqrt((float)(diff / data.Length)) / rms;
            Debug.Log($"[TR] Engine loop: rms {rms:F3}, peak {peak:F3}, brightness {brightness:F3}");
            Assert.Greater(rms, 0.3f, "loud enough");
            Assert.LessOrEqual(peak, 1f, "no clipping");
            Assert.Greater(brightness, 0.032f, "enough energy above the speaker's low cut-off");
            float seam = Mathf.Abs(data[0] - data[data.Length - 1]);
            Assert.Less(seam, 0.1f, "loop seam is smooth");
        }

        [Serializable] private sealed class MusicEntry { public string use = null, file = null, license = null, url = null, sha256 = null; }
        [Serializable] private sealed class MusicManifest { public MusicEntry[] tracks = null; }

        /// <summary>
        /// Shipped music must be CC0 (no attribution clause, nothing to show in-game), traceable to its source, and every
        /// track theme plus the menu must have its own licensed track wired into the AudioLibrary, looping and in stereo.
        /// </summary>
        [Test]
        public void LicensedMusicIsCC0AndCoversMenuAndEveryTheme()
        {
            var m = JsonUtility.FromJson<MusicManifest>(File.ReadAllText("Art/Music/music.json"));
            Assert.NotNull(m.tracks);
            foreach (MusicEntry e in m.tracks)
            {
                StringAssert.StartsWith("CC0", e.license, e.file);
                StringAssert.StartsWith("https://", e.url, e.file);
                Assert.AreEqual(64, e.sha256.Length, e.file);
                Assert.IsTrue(File.Exists("Art/Music/" + e.file), e.file);
            }
            var lib = AssetDatabase.LoadAssetAtPath<AudioLibrary>("Assets/ScriptableObjects/AudioLibrary.asset");
            Assert.NotNull(lib, "run setup first");
            Assert.IsTrue(AssetDatabase.GetAssetPath(lib.menuMusic).StartsWith("Assets/Audio/Music/Tracks/"), "menu uses the licensed track");
            Assert.Greater(lib.menuMusicVolume, 0.3f);
            foreach (TrackTheme th in Enum.GetValues(typeof(TrackTheme)))
            {
                MusicTrack t = lib.RaceMusicFor((int)th);
                Assert.NotNull(t.clip, th.ToString());
                Assert.IsTrue(AssetDatabase.GetAssetPath(t.clip).StartsWith("Assets/Audio/Music/Tracks/"), th + " has its own licensed track");
                Assert.AreEqual(2, t.clip.channels, th + " stereo");
                Assert.Greater(t.clip.length, 30f, th + " long enough not to feel repetitive");
                Assert.That(t.volume, Is.InRange(0.15f, 0.6f), th + " sits under the engine");
            }
        }
    }
}
