using UnityEngine;

namespace TurboRush.Track
{
    /// <summary>
    /// Blender scenery props (Tools/Blender/props.py → Art/Props/Props.fbx, converted by PropBuilder). Each mesh has
    /// its origin at the centre of its base, Y up, metres, ambient occlusion baked into the vertex colours and vertex
    /// alpha marking the parts tinted from the track palette (see <see cref="MeshKit.Stamp"/>).
    /// SceneryBuilder and TrackBuilder stamp them into their merged chunk meshes at race load (no extra draw calls).
    /// </summary>
    [CreateAssetMenu(menuName = "Turbo Rush/Prop Library", fileName = "PropLibrary")]
    public sealed class PropLibrary : ScriptableObject
    {
        public Mesh[] trees;
        public Mesh[] pines;
        public Mesh[] palms;
        public Mesh[] cacti;
        public Mesh[] rocks;
        public Mesh[] bushes;
        [Tooltip("Inland houses (cottage, two-storey).")] public Mesh[] houses;
        [Tooltip("Coastal beach huts.")] public Mesh[] huts;
        public Mesh windmill;
        [Tooltip("Start gantry side post; the start lights face -Z (towards the grid).")] public Mesh gantryTower;
        [Tooltip("Start gantry beam, 1 m wide in X (stretched across the road), centred on its origin.")] public Mesh gantryBeam;

        public bool IsComplete =>
            Ok(trees) && Ok(pines) && Ok(palms) && Ok(cacti) && Ok(rocks) && Ok(bushes) && Ok(houses) && Ok(huts) &&
            windmill != null && gantryTower != null && gantryBeam != null;

        private static bool Ok(Mesh[] a)
        {
            if (a == null || a.Length == 0) return false;
            foreach (Mesh m in a) if (m == null) return false;
            return true;
        }
    }
}
