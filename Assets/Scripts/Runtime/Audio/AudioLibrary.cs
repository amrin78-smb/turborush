using System;
using UnityEngine;

namespace TurboRush.Audio
{
    /// <summary>All clips in one place. Generated placeholders live in Assets/Audio; replace clips here to re-skin.</summary>
    [CreateAssetMenu(menuName = "Turbo Rush/Audio Library", fileName = "AudioLibrary")]
    public sealed class AudioLibrary : ScriptableObject
    {
        public AudioClip menuMusic;
        [Range(0f, 1f)] public float menuMusicVolume = 1f;
        [Tooltip("Fallback race music when a track theme has no clip of its own.")]
        public AudioClip raceMusic;
        [Tooltip("Race music per TrackTheme (index = (int)TrackTheme). Empty entries use raceMusic.")]
        public MusicTrack[] themeMusic = new MusicTrack[0];
        public AudioClip engineLoop;
        public AudioClip offroadLoop;
        public AudioClip[] sfx = new AudioClip[18]; // indexed by Sfx
        [Range(0f, 1f)] public float raceMusicVolume = 0.35f;
        [Range(0f, 1f)] public float engineVolume = 0.7f;

        /// <summary>Race music for a track theme and its mix level; falls back to the shared race loop.</summary>
        public MusicTrack RaceMusicFor(int theme)
        {
            if (themeMusic != null && theme >= 0 && theme < themeMusic.Length && themeMusic[theme].clip != null) return themeMusic[theme];
            return new MusicTrack { clip = raceMusic, volume = raceMusicVolume };
        }

        public AudioClip Get(Sfx s)
        {
            int i = (int)s;
            return sfx != null && i < sfx.Length ? sfx[i] : null;
        }
    }

    [Serializable]
    public struct MusicTrack
    {
        public AudioClip clip;
        [Range(0f, 1f)] public float volume;
    }
}
