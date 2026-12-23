using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace TurboRush.Track
{
    /// <summary>
    /// Tiny flat-shaded mesh builder (vertex colours, optional UVs, an emission channel in UV2.x and a surface finish
    /// in UV2.y for the CarPaint shader). Triangles added with explicit normals (<see cref="TriN"/>) keep them.
    /// Used at load time for track/scenery and in the Editor for cars. Not for per-frame use.
    /// Normals: a kit without <see cref="TriN"/> or <see cref="Stamp"/> recalculates them in <see cref="ToMesh"/>.
    /// The first explicit-normal call switches the kit to explicit normals (earlier and later flat parts get face normals).
    /// </summary>
    public sealed class MeshKit
    {
        public readonly List<Vector3> V = new List<Vector3>(4096);
        public readonly List<Color32> C = new List<Color32>(4096);
        public readonly List<Vector2> UV = new List<Vector2>(4096);
        public readonly List<Vector2> UV2 = new List<Vector2>(4096);
        public readonly List<int> T = new List<int>(8192);
        public readonly List<Vector3> N = new List<Vector3>();
        public float Emission;
        /// <summary>Surface finish for TurboRush/CarPaint: 0 matte, 0..1 clear coat, 2 chrome.</summary>
        public float Finish;
        public bool PaintMask; // when true vertex alpha = 1 (painted with the material's _Paint colour)
        public float StampUVScale = 0.4f; // detail-texture repeats per metre on stamped props

        public int VertexCount => V.Count;

        public void Clear()
        {
            V.Clear(); C.Clear(); UV.Clear(); UV2.Clear(); T.Clear(); N.Clear();
            Emission = 0f;
            Finish = 0f;
            PaintMask = false;
        }

        private bool Explicit => N.Count > 0;

        /// <summary>Switch to explicit normals: give every existing vertex the normal of a triangle that uses it.</summary>
        private void MakeExplicit()
        {
            if (Explicit || V.Count == 0) return;
            var n = new Vector3[V.Count];
            for (int i = 0; i < T.Count; i += 3)
            {
                Vector3 f = Vector3.Cross(V[T[i + 1]] - V[T[i]], V[T[i + 2]] - V[T[i]]);
                n[T[i]] += f; n[T[i + 1]] += f; n[T[i + 2]] += f;
            }
            for (int i = 0; i < n.Length; i++) N.Add(n[i].sqrMagnitude > 1e-12f ? n[i].normalized : Vector3.up);
        }

        /// <summary>Face normals for vertices added by a flat primitive while the kit uses explicit normals.</summary>
        private void FlatNormals(int firstVertex, int firstIndex)
        {
            if (!Explicit) return;
            for (int v = N.Count; v < V.Count; v++) N.Add(Vector3.zero);
            for (int i = firstIndex; i < T.Count; i += 3)
            {
                Vector3 f = Vector3.Cross(V[T[i + 1]] - V[T[i]], V[T[i + 2]] - V[T[i]]);
                N[T[i]] += f; N[T[i + 1]] += f; N[T[i + 2]] += f;
            }
            for (int v = firstVertex; v < V.Count; v++) N[v] = N[v].sqrMagnitude > 1e-12f ? N[v].normalized : Vector3.up;
        }

        private void Add(Vector3 p, Color col, Vector2 uv)
        {
            V.Add(p);
            Color32 c = col;
            c.a = PaintMask ? (byte)255 : (byte)0;
            C.Add(c);
            UV.Add(uv);
            UV2.Add(new Vector2(Emission, Finish));
        }

        /// <summary>Triangle with its own vertex normals (smooth shading). Use for every triangle of a mesh or none.</summary>
        public void TriN(Vector3 a, Vector3 b, Vector3 c, Vector3 na, Vector3 nb, Vector3 nc, Color col)
        {
            MakeExplicit();
            int i = V.Count;
            Add(a, col, Vector2.zero); Add(b, col, Vector2.up); Add(c, col, Vector2.one);
            N.Add(na); N.Add(nb); N.Add(nc);
            T.Add(i); T.Add(i + 1); T.Add(i + 2);
        }

        /// <summary>Quad a-b-c-d, clockwise when seen from the visible side.</summary>
        public void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Color col)
        {
            int i = V.Count;
            int t = T.Count;
            Add(a, col, Vector2.zero); Add(b, col, Vector2.up); Add(c, col, Vector2.one); Add(d, col, Vector2.right);
            T.Add(i); T.Add(i + 1); T.Add(i + 2);
            T.Add(i); T.Add(i + 2); T.Add(i + 3);
            FlatNormals(i, t);
        }

        public void QuadUV(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Color col, Vector2 ua, Vector2 ub, Vector2 uc, Vector2 ud)
        {
            int i = V.Count;
            int t = T.Count;
            Add(a, col, ua); Add(b, col, ub); Add(c, col, uc); Add(d, col, ud);
            T.Add(i); T.Add(i + 1); T.Add(i + 2);
            T.Add(i); T.Add(i + 2); T.Add(i + 3);
            FlatNormals(i, t);
        }

        public void Tri(Vector3 a, Vector3 b, Vector3 c, Color col)
        {
            int i = V.Count, t = T.Count;
            Add(a, col, Vector2.zero); Add(b, col, Vector2.up); Add(c, col, Vector2.one);
            T.Add(i); T.Add(i + 1); T.Add(i + 2);
            FlatNormals(i, t);
        }

        /// <summary>
        /// Copies a prop mesh (see <see cref="PropMesh"/>) with its own normals. Vertex alpha picks the colour:
        /// about 1 = rgb × tintA, about 0.5 = rgb × tintB, 0 = rgb as modelled. Emission/finish follow the kit's settings.
        /// </summary>
        public void Stamp(PropMesh prop, Matrix4x4 m, Color tintA, Color tintB)
        {
            if (prop == null || prop.V == null) return;
            MakeExplicit();
            int i0 = V.Count;
            Matrix4x4 nm = m.inverse.transpose;
            bool flip = m.determinant < 0f;
            for (int i = 0; i < prop.V.Length; i++)
            {
                Color32 c = prop.C[i];
                Color tint = c.a > 191 ? tintA : c.a > 63 ? tintB : Color.white;
                Vector3 w = m.MultiplyPoint3x4(prop.V[i]), wn = nm.MultiplyVector(prop.N[i]).normalized;
                // World-space box projection for the props' detail texture (consistent density whatever the scale).
                Vector3 an = new Vector3(Mathf.Abs(wn.x), Mathf.Abs(wn.y), Mathf.Abs(wn.z));
                Vector2 uv = an.y >= an.x && an.y >= an.z ? new Vector2(w.x, w.z) : an.x >= an.z ? new Vector2(w.z, w.y) : new Vector2(w.x, w.y);
                Add(w, new Color(c.r / 255f * tint.r, c.g / 255f * tint.g, c.b / 255f * tint.b), uv * StampUVScale);
                N.Add(wn);
            }
            for (int i = 0; i < prop.T.Length; i += 3)
            {
                T.Add(i0 + prop.T[i]);
                T.Add(i0 + prop.T[flip ? i + 2 : i + 1]);
                T.Add(i0 + prop.T[flip ? i + 1 : i + 2]);
            }
        }

        /// <summary>
        /// Smooth grid surface with shared vertices: rows × cols points, row-major. Columns wrap round when wrap is set.
        /// Vertex normals are averaged from the faces around each vertex, so the surface shades without facets.
        /// The winding is chosen so the first quad faces viewFrom.
        /// </summary>
        /// With weldEnds (and no wrap) the first and last columns share normals: a closed ring with a UV seam column.
        public void Surface(IList<Vector3> p, IList<Color> col, int rows, int cols, bool wrap, Vector3 viewFrom,
                            IList<Vector2> uv = null, bool weldEnds = false)
        {
            if (rows < 2 || cols < 2 || p.Count != rows * cols || col.Count != p.Count || (uv != null && uv.Count != p.Count))
                throw new System.ArgumentException("Surface grid size");
            MakeExplicit();
            int i0 = V.Count;
            for (int k = 0; k < p.Count; k++) Add(p[k], col[k], uv != null ? uv[k] : Vector2.zero);
            Vector3 f0 = Vector3.Cross(p[cols] - p[0], p[cols + 1] - p[0]);
            bool flip = Vector3.Dot(f0, viewFrom - p[0]) < 0f;
            var acc = new Vector3[p.Count];
            void Face(int a, int b, int c)
            {
                if (flip) { int t = b; b = c; c = t; }
                T.Add(i0 + a); T.Add(i0 + b); T.Add(i0 + c);
                Vector3 f = Vector3.Cross(p[b] - p[a], p[c] - p[a]);
                acc[a] += f; acc[b] += f; acc[c] += f;
            }
            int cmax = wrap ? cols : cols - 1;
            for (int r = 0; r < rows - 1; r++)
            for (int c = 0; c < cmax; c++)
            {
                int a = r * cols + c, b = r * cols + (c + 1) % cols, d = a + cols, e = b + cols;
                Face(a, d, e);
                Face(a, e, b);
            }
            if (weldEnds && !wrap)
                for (int r = 0; r < rows; r++)
                {
                    Vector3 sum = acc[r * cols] + acc[r * cols + cols - 1];
                    acc[r * cols] = acc[r * cols + cols - 1] = sum;
                }
            for (int k = 0; k < acc.Length; k++) N.Add(acc[k].sqrMagnitude > 1e-12f ? acc[k].normalized : Vector3.up);
        }

        /// <summary>
        /// Smooth ellipsoid (lon × lat grid, shared vertices, true ellipsoid normals), coloured from bottom to top.
        /// flatBottom in [-1, 1] squashes everything below that height (in radii) flat, as for a cartoon cloud.
        /// </summary>
        public void Ellipsoid(Vector3 center, Vector3 scale, Color top, Color bottom, int lon = 10, int lat = 6, float flatBottom = -1f)
        {
            MakeExplicit();
            int i0 = V.Count, cols = lon + 1;
            for (int j = 0; j <= lat; j++)
            for (int i = 0; i <= lon; i++)
            {
                float phi = j / (float)lat * Mathf.PI, th = i / (float)lon * Mathf.PI * 2f;
                Vector3 d = new Vector3(Mathf.Sin(phi) * Mathf.Cos(th), Mathf.Cos(phi), Mathf.Sin(phi) * Mathf.Sin(th));
                Vector3 n = new Vector3(d.x / scale.x, d.y / scale.y, d.z / scale.z).normalized;
                if (d.y < flatBottom) { d.y = flatBottom; n = Vector3.Slerp(n, Vector3.down, 0.6f).normalized; }
                Add(center + Vector3.Scale(d, scale), Color.Lerp(bottom, top, d.y * 0.5f + 0.5f), Vector2.zero);
                N.Add(n);
            }
            for (int j = 0; j < lat; j++)
            for (int i = 0; i < lon; i++)
            {
                int a = i0 + j * cols + i, b = a + 1, c = a + cols, e = c + 1;
                // outward-facing (clockwise seen from outside)
                T.Add(a); T.Add(b); T.Add(e);
                T.Add(a); T.Add(e); T.Add(c);
            }
        }

        /// <summary>Oriented box. rot rotates the local axes; size is full extents.</summary>
        public void Box(Vector3 center, Vector3 size, Quaternion rot, Color col, Color? top = null)
        {
            Vector3 x = rot * new Vector3(size.x * 0.5f, 0, 0), y = rot * new Vector3(0, size.y * 0.5f, 0), z = rot * new Vector3(0, 0, size.z * 0.5f);
            Vector3 p000 = center - x - y - z, p100 = center + x - y - z, p010 = center - x + y - z, p110 = center + x + y - z;
            Vector3 p001 = center - x - y + z, p101 = center + x - y + z, p011 = center - x + y + z, p111 = center + x + y + z;
            Quad(p010, p011, p111, p110, top ?? col);   // top
            Quad(p001, p000, p100, p101, col);          // bottom
            Quad(p000, p010, p110, p100, col);          // back (-z)
            Quad(p101, p111, p011, p001, col);          // front (+z)
            Quad(p001, p011, p010, p000, col);          // left
            Quad(p100, p110, p111, p101, col);          // right
        }

        /// <summary>Vertical prism/cylinder from base centre (axis = up) with n sides; top radius may differ (cone/frustum).</summary>
        public void Prism(Vector3 baseCenter, Vector3 up, float r0, float r1, float height, int sides, Color col, float twist = 0f, Color? capColor = null)
        {
            up.Normalize();
            Vector3 side = Vector3.Cross(up, Mathf.Abs(up.y) > 0.9f ? Vector3.forward : Vector3.up).normalized;
            Vector3 fwd = Vector3.Cross(side, up);
            Vector3 topC = baseCenter + up * height;
            for (int i = 0; i < sides; i++)
            {
                float a0 = (i / (float)sides) * Mathf.PI * 2f + twist, a1 = ((i + 1) / (float)sides) * Mathf.PI * 2f + twist;
                Vector3 d0 = side * Mathf.Cos(a0) + fwd * Mathf.Sin(a0), d1 = side * Mathf.Cos(a1) + fwd * Mathf.Sin(a1);
                Vector3 b0 = baseCenter + d0 * r0, b1 = baseCenter + d1 * r0;
                if (r1 <= 0.001f) Tri(b0, topC, b1, col);
                else
                {
                    Vector3 t0 = topC + d0 * r1, t1 = topC + d1 * r1;
                    Quad(b0, t0, t1, b1, col);
                    Tri(topC, t1, t0, capColor ?? col);
                }
            }
        }

        /// <summary>Low-poly blob (octahedron subdivided once) squashed by scale and roughened deterministically.</summary>
        public void Blob(Vector3 center, Vector3 scale, Color col, Color? colB, int seed, float rough = 0.18f)
        {
            Vector3[] o = { Vector3.up, Vector3.forward, Vector3.right, Vector3.back, Vector3.left, Vector3.down };
            int[] f = { 0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 1, 5, 2, 1, 5, 3, 2, 5, 4, 3, 5, 1, 4 };
            var rng = new System.Random(seed);
            Vector3 J(Vector3 v)
            {
                // deterministic per-direction jitter so shared corners stay shared
                float h = Mathf.Sin(v.x * 12.9898f + v.y * 78.233f + v.z * 37.719f + seed * 0.618f) * 43758.5453f;
                h -= Mathf.Floor(h);
                return v.normalized * (1f + (h - 0.5f) * 2f * rough);
            }
            for (int i = 0; i < f.Length; i += 3)
            {
                Vector3 a = o[f[i]], b = o[f[i + 1]], c = o[f[i + 2]];
                Vector3 ab = (a + b).normalized, bc = (b + c).normalized, ca = (c + a).normalized;
                Vector3[] tri = { a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca };
                for (int k = 0; k < tri.Length; k += 3)
                {
                    Color cc = colB.HasValue && rng.NextDouble() < 0.35 ? colB.Value : col;
                    Tri(center + Vector3.Scale(J(tri[k]), scale), center + Vector3.Scale(J(tri[k + 1]), scale), center + Vector3.Scale(J(tri[k + 2]), scale), cc);
                }
            }
        }

        public Mesh ToMesh(string name)
        {
            var m = new Mesh { name = name };
            if (V.Count > 65000) m.indexFormat = IndexFormat.UInt32;
            m.SetVertices(V);
            m.SetColors(C);
            m.SetUVs(0, UV);
            m.SetUVs(1, UV2);
            m.SetTriangles(T, 0);
            if (N.Count == 0) m.RecalculateNormals();
            else if (N.Count == V.Count) m.SetNormals(N);
            else throw new System.InvalidOperationException(name + ": normals out of step with vertices");
            m.RecalculateBounds();
            m.UploadMeshData(false);
            return m;
        }
    }
}
