using System.Collections.Generic;
using UnityEngine;

namespace TurboRush.Track
{
    /// <summary>A prop mesh's arrays, read once per race load (Mesh.vertices etc. allocate on every call).</summary>
    public sealed class PropMesh
    {
        public Vector3[] V;
        public Vector3[] N;
        public Color32[] C;
        public int[] T;
        public Bounds Bounds;

        private static readonly Dictionary<Mesh, PropMesh> s_Cache = new Dictionary<Mesh, PropMesh>();

        public static PropMesh From(Mesh m)
        {
            if (m == null) return null;
            if (s_Cache.TryGetValue(m, out PropMesh p)) return p;
            p = new PropMesh { V = m.vertices, N = m.normals, C = m.colors32, T = m.triangles, Bounds = m.bounds };
            if (p.N == null || p.N.Length != p.V.Length || p.C == null || p.C.Length != p.V.Length)
                throw new System.InvalidOperationException(m.name + ": prop mesh needs normals and colours");
            s_Cache[m] = p;
            return p;
        }

        public static PropMesh[] From(Mesh[] ms)
        {
            if (ms == null) return null;
            var r = new PropMesh[ms.Length];
            for (int i = 0; i < ms.Length; i++) r[i] = From(ms[i]);
            return r;
        }
    }
}
