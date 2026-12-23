using System.Collections.Generic;
using TurboRush.Core;
using TurboRush.Platform;
using UnityEngine;

namespace TurboRush.Track
{
    /// <summary>
    /// Deterministic scenery from the track's seed and theme: ground (flattened under ground-level road), sea,
    /// distant mountain ring, clouds, trees/bushes/rocks/cacti/houses/windmills (Blender props from the PropLibrary,
    /// with baked AO and palette tints; simple primitives if no library is given). Everything is vertex-coloured and merged into a few
    /// chunked meshes (one shared material) to keep draw calls low on the Redmi A3.
    /// </summary>
    public static class SceneryBuilder
    {
        private sealed class Proximity
        {
            private readonly Dictionary<long, List<Vector4>> m_Cells = new Dictionary<long, List<Vector4>>();
            private const float Cell = 30f;

            public Proximity(TrackDefinition def, TrackPath path)
            {
                for (float d = 0; d < path.Length; d += 4f)
                {
                    Vector3 p = path.PositionAt(d, 0f);
                    bool bridge = def.IsBridge(d / path.Length) || p.y - def.groundHeight > def.bridgeMinHeight;
                    Add(new Vector4(p.x, p.y, p.z, bridge ? 1f : 0f));
                }
            }

            private static long Key(int x, int z) => ((long)x << 32) ^ (uint)z;

            private void Add(Vector4 p)
            {
                long k = Key(Mathf.FloorToInt(p.x / Cell), Mathf.FloorToInt(p.z / Cell));
                if (!m_Cells.TryGetValue(k, out List<Vector4> l)) m_Cells[k] = l = new List<Vector4>();
                l.Add(p);
            }

            public float Nearest(float x, float z, float range, out float y) => Nearest(x, z, range, out y, out _);

            /// <summary>Horizontal distance to the nearest centreline point (capped at range), its height and whether it is a bridge.</summary>
            public float Nearest(float x, float z, float range, out float y, out bool bridge)
            {
                int cx = Mathf.FloorToInt(x / Cell), cz = Mathf.FloorToInt(z / Cell);
                int r = Mathf.CeilToInt(range / Cell);
                float best = range * range;
                y = 0f;
                bridge = false;
                for (int i = -r; i <= r; i++)
                for (int j = -r; j <= r; j++)
                {
                    if (!m_Cells.TryGetValue(Key(cx + i, cz + j), out List<Vector4> l)) continue;
                    foreach (Vector4 p in l)
                    {
                        float dx = p.x - x, dz = p.z - z, sq = dx * dx + dz * dz;
                        if (sq < best) { best = sq; y = p.y; bridge = p.w > 0.5f; }
                    }
                }
                return Mathf.Sqrt(best);
            }
        }

        public static void Build(TrackDefinition def, TrackPath path, RaceMaterials mats, QualityProfile q, Transform parent, out Vector3 center, out float extent,
                                 PropLibrary props = null)
        {
            if (props != null && !props.IsComplete) props = null;
            PropMesh[] treeM = props != null ? PropMesh.From(props.trees) : null, pineM = props != null ? PropMesh.From(props.pines) : null;
            PropMesh[] palmM = props != null ? PropMesh.From(props.palms) : null, cactusM = props != null ? PropMesh.From(props.cacti) : null;
            PropMesh[] rockM = props != null ? PropMesh.From(props.rocks) : null, bushM = props != null ? PropMesh.From(props.bushes) : null;
            PropMesh[] houseM = props != null ? PropMesh.From(props.houses) : null, hutM = props != null ? PropMesh.From(props.huts) : null;
            PropMesh millM = props != null ? PropMesh.From(props.windmill) : null;
            PropMesh Pick(PropMesh[] a, System.Random r) => a[r.Next(a.Length)];
            float lastYaw = 0f;
            Matrix4x4 Place(Vector3 p, System.Random r, Vector3 scale) => Matrix4x4.TRS(p, Quaternion.Euler(0f, lastYaw = (float)r.NextDouble() * 360f, 0f), scale);
            var root = new GameObject("Scenery").transform;
            root.SetParent(parent, false);
            var prox = new Proximity(def, path);
            Bounds b = new Bounds(path.PositionAt(0, 0), Vector3.zero);
            for (float d = 0; d < path.Length; d += 10f) b.Encapsulate(path.PositionAt(d, 0));
            Vector3 ctr = new Vector3(b.center.x, def.groundHeight, b.center.z);
            float ext = Mathf.Max(b.extents.x, b.extents.z);
            center = ctr;
            extent = ext;
            float radius = Mathf.Max(def.sceneryRadius, ext + 150f);
            var rng = new System.Random(def.seed);
            TrackPalette c = def.palette;
            float clear = def.roadHalfWidth + def.shoulderWidth + 6f;

            BuildGround(def, path, mats, root, prox, ctr, ext, radius);
            if (def.sea) BuildSea(def, mats, root, ctr);

            // Props, grouped into a 3×3 grid of meshes for culling.
            var kits = new MeshKit[9];
            for (int i = 0; i < kits.Length; i++) kits[i] = new MeshKit();
            MeshKit KitAt(Vector3 p)
            {
                int gx = Mathf.Clamp(Mathf.FloorToInt((p.x - ctr.x + radius) / (2f * radius) * 3f), 0, 2);
                int gz = Mathf.Clamp(Mathf.FloorToInt((p.z - ctr.z + radius) / (2f * radius) * 3f), 0, 2);
                return kits[gx * 3 + gz];
            }
            float density = q.sceneryDensity;

            // Soft contact shadows under the Blender props: one merged mesh with the blob-shadow shader (one draw call).
            // MeshKit writes UV2 = (Emission, Finish), which the shader reads as (shape: 0 box / 1 round, strength).
            var shadows = new MeshKit();
            void Shadow(Vector3 p, float hx, float hz, float yawDeg, bool round, float strength)
            {
                if (props == null) return;
                Quaternion r = Quaternion.Euler(0f, yawDeg, 0f);
                Vector3 C(float x, float z)
                {
                    Vector3 w = p + r * new Vector3(x, 0f, z);
                    w.y = GroundHeight(def, w.x, w.z, prox, ctr, ext, out _) + 0.12f;
                    return w;
                }
                shadows.Emission = round ? 1f : 0f;
                shadows.Finish = strength;
                shadows.QuadUV(C(-hx, -hz), C(-hx, hz), C(hx, hz), C(hx, -hz), Color.white, Vector2.zero, Vector2.up, Vector2.one, Vector2.right);
            }

            bool TryPlace(float minClear, out Vector3 pos)
            {
                for (int attempt = 0; attempt < 12; attempt++)
                {
                    float ang = (float)rng.NextDouble() * Mathf.PI * 2f;
                    float rad = Mathf.Sqrt((float)rng.NextDouble()) * radius;
                    float x = ctr.x + Mathf.Cos(ang) * rad, z = ctr.z + Mathf.Sin(ang) * rad;
                    float dist = prox.Nearest(x, z, minClear + 40f, out float ty);
                    if (dist < minClear) continue;
                    float gy = GroundHeight(def, x, z, prox, ctr, ext, out _);
                    if (def.sea && gy < def.seaLevel + 0.8f) continue;
                    pos = new Vector3(x, gy, z);
                    return true;
                }
                pos = Vector3.zero;
                return false;
            }

            int trees = Mathf.RoundToInt(def.treeCount * density);
            for (int i = 0; i < trees; i++)
            {
                if (!TryPlace(clear + 4f, out Vector3 p)) continue;
                float s = 0.8f + (float)rng.NextDouble() * 0.7f;
                if (def.theme == TrackTheme.Skyway) s *= 1.4f; // seen from above, a bit larger reads better
                MeshKit k = KitAt(p);
                if (props != null)
                {
                    float shade = (float)rng.NextDouble();
                    if (def.theme == TrackTheme.Coastal)
                    {
                        k.Stamp(Pick(palmM, rng), Place(p, rng, Vector3.one * s), Color.Lerp(c.scenery, new Color(0.2f, 0.65f, 0.25f), 0.5f), Color.white);
                        Shadow(p, 2.4f * s, 2.4f * s, 0f, true, 0.4f);
                    }
                    else if (rng.NextDouble() < 0.45)
                    {
                        k.Stamp(Pick(pineM, rng), Place(p, rng, Vector3.one * s), Color.Lerp(c.scenery, Color.black, 0.1f + shade * 0.1f), Color.white);
                        Shadow(p, 2.6f * s, 2.6f * s, 0f, true, 0.5f);
                    }
                    else
                    {
                        k.Stamp(Pick(treeM, rng), Place(p, rng, new Vector3(s, s * (0.9f + shade * 0.2f), s)), Color.Lerp(c.scenery, new Color(0.55f, 0.78f, 0.25f), shade * 0.5f), Color.white);
                        Shadow(p, 2.8f * s, 2.8f * s, 0f, true, 0.55f);
                    }
                }
                else if (def.theme == TrackTheme.Coastal) Palm(k, p, s, rng, c);
                else if (rng.NextDouble() < 0.45) Pine(k, p, s, c, rng);
                else RoundTree(k, p, s, c, rng);
            }
            if (props != null && def.treeCount > 0)
            {
                // Bushes fill the gaps between trees (Blender props only; the old primitive set had none).
                int bushes = Mathf.RoundToInt(def.treeCount * 0.4f * density);
                for (int i = 0; i < bushes; i++)
                {
                    if (!TryPlace(clear + 2f, out Vector3 p)) continue;
                    float s = 0.8f + (float)rng.NextDouble() * 0.8f;
                    KitAt(p).Stamp(bushM[0], Place(p + Vector3.down * 0.1f, rng, new Vector3(s, s * 0.85f, s)), Color.Lerp(c.scenery, new Color(0.6f, 0.82f, 0.3f), (float)rng.NextDouble() * 0.4f), Color.white);
                    Shadow(p, 1.6f * s, 1.6f * s, 0f, true, 0.45f);
                }
            }
            int rocks = Mathf.RoundToInt(def.rockCount * density);
            for (int i = 0; i < rocks; i++)
            {
                if (!TryPlace(clear + 6f, out Vector3 p)) continue;
                float s = def.theme == TrackTheme.Desert ? 6f + (float)rng.NextDouble() * 18f : 2f + (float)rng.NextDouble() * 5f;
                Vector3 scale = new Vector3(s, s * (def.theme == TrackTheme.Desert ? 0.9f + (float)rng.NextDouble() * 1.4f : 0.6f), s * 0.9f);
                if (props != null) KitAt(p).Stamp(Pick(rockM, rng), Place(p - Vector3.up * 0.15f * scale.y, rng, scale), Color.Lerp(c.sceneryAlt, Color.white, 0.1f), Color.white);
                else KitAt(p).Blob(p + Vector3.up * scale.y * 0.35f, scale, c.sceneryAlt, Color.Lerp(c.sceneryAlt, Color.white, 0.2f), rng.Next(), 0.22f);
            }
            int cacti = Mathf.RoundToInt(def.cactusCount * density);
            for (int i = 0; i < cacti; i++)
            {
                if (!TryPlace(clear + 3f, out Vector3 p)) continue;
                float cs = 0.8f + (float)rng.NextDouble() * 0.8f;
                if (props != null)
                {
                    KitAt(p).Stamp(Pick(cactusM, rng), Place(p, rng, Vector3.one * cs), Color.white, Color.white);
                    Shadow(p, 1.3f * cs, 1.3f * cs, 0f, true, 0.35f);
                }
                else Cactus(KitAt(p), p, cs, c);
            }
            int houses = Mathf.RoundToInt(def.buildingCount * density);
            for (int i = 0; i < houses; i++)
            {
                if (!TryPlace(clear + 12f, out Vector3 p)) continue;
                if (props != null)
                {
                    bool hut = def.theme == TrackTheme.Coastal && rng.NextDouble() < 0.6;
                    Color wall = HouseWalls[rng.Next(HouseWalls.Length)], roof = HouseRoofs[rng.Next(HouseRoofs.Length)];
                    PropMesh hm = hut ? Pick(hutM, rng) : Pick(houseM, rng);
                    float hs = 0.95f + (float)rng.NextDouble() * 0.25f;
                    KitAt(p).Stamp(hm, Place(p, rng, Vector3.one * hs), wall, roof);
                    Shadow(p, (hm.Bounds.extents.x + 0.8f) * hs, (hm.Bounds.extents.z + 0.8f) * hs, lastYaw, false, 0.5f);
                }
                else House(KitAt(p), p, rng);
            }
            int mills = Mathf.RoundToInt(def.windmillCount * Mathf.Lerp(0.5f, 1f, density));
            for (int i = 0; i < mills; i++)
            {
                if (!TryPlace(clear + 25f, out Vector3 p)) continue;
                if (props != null)
                {
                    KitAt(p).Stamp(millM, Place(p, rng, Vector3.one * (1f + (float)rng.NextDouble() * 0.3f)), Color.white, Color.white);
                    Shadow(p, 5f, 5f, 0f, true, 0.5f);
                }
                else Windmill(KitAt(p), p, rng);
            }
            for (int i = 0; i < kits.Length; i++)
                if (kits[i].VertexCount > 0) TrackBuilder.AddRenderer(root, "Props" + i, kits[i].ToMesh("Props" + i), props != null && mats.props != null ? mats.props : mats.vertexLit, true);
            if (shadows.VertexCount > 0 && mats.blobShadow != null) TrackBuilder.AddRenderer(root, "PropShadows", shadows.ToMesh("PropShadows"), mats.blobShadow);

            // Mountains and clouds: single far meshes, inside the far clip and softened by fog.
            var far = new MeshKit();
            if (def.mountainRing && q.distantMountains)
            {
                float ringR = Mathf.Min(radius + 250f, q.farClip * 0.82f);
                var mtn = new MeshKit();
                Mountains(mtn, def, q, ctr, ringR, rng);
                TrackBuilder.AddRenderer(root, "Mountains", mtn.ToMesh("Mountains"), MountainMaterial(def, mats));
            }
            int clouds = Mathf.RoundToInt(def.cloudCount * Mathf.Lerp(0.6f, 1f, density));
            for (int i = 0; i < clouds; i++)
            {
                float ang = (float)rng.NextDouble() * Mathf.PI * 2f;
                float rr = radius * (0.5f + (float)rng.NextDouble() * 0.9f);
                float alt = def.theme == TrackTheme.Skyway ? def.groundHeight + 25f + (float)rng.NextDouble() * 140f : 120f + (float)rng.NextDouble() * 120f;
                Vector3 p = new Vector3(ctr.x + Mathf.Cos(ang) * rr, alt, ctr.z + Mathf.Sin(ang) * rr);
                if (prox.Nearest(p.x, p.z, 60f, out float ty) < 50f && Mathf.Abs(ty - alt) < 30f) continue; // never on the road
                int puffs = 3 + rng.Next(3);
                far.Emission = 0.55f; // soft, bright clouds rather than grey rocks
                for (int k = 0; k < puffs; k++)
                {
                    // Smooth puffs with flat bases; the middle ones are taller so each cloud has a rounded crown.
                    float mid = 1f - Mathf.Abs(k - (puffs - 1) * 0.5f) / puffs;
                    Vector3 off = new Vector3((k - (puffs - 1) * 0.5f) * 15f + ((float)rng.NextDouble() - 0.5f) * 8f, 0f, ((float)rng.NextDouble() - 0.5f) * 16f);
                    float s = (11f + (float)rng.NextDouble() * 9f) * (0.75f + 0.5f * mid);
                    far.Ellipsoid(p + off, new Vector3(s * 1.35f, s * 0.75f, s), Color.white, new Color(0.84f, 0.89f, 0.97f), 9, 5, -0.35f);
                }
                far.Emission = 0f;
            }
            if (far.VertexCount > 0) TrackBuilder.AddRenderer(root, "FarScenery", far.ToMesh("FarScenery"), mats.vertexLit);
        }

        /// <summary>
        /// Distant ranges: two continuous rings (tall far range, lower foothills in front) of smooth-shaded surface with a
        /// ridge line made from overlapping peaks, snow caps above a noisy snow line, and flat-topped banded mesas in the
        /// desert. One surface per ring, so the silhouette has no gaps and no facets.
        /// </summary>
        private static void Mountains(MeshKit far, TrackDefinition def, QualityProfile q, Vector3 ctr, float ringR, System.Random rng)
        {
            TrackPalette c = def.palette;
            bool desert = def.theme == TrackTheme.Desert;
            int segs = q.level == 0 ? 144 : 200;
            Color rock = c.mountain;
            Color foot = desert ? Color.Lerp(c.mountain, c.sceneryAlt, 0.35f) : Color.Lerp(c.mountain, c.scenery, 0.4f) * 0.9f;
            float snowLine = def.theme == TrackTheme.Skyway ? 0.5f : 0.66f;
            Range(far, def, ctr, rng, segs, ringR * 0.97f, ringR * 1.08f, desert ? 75f : 150f, desert ? 150f : 290f, 13, rock, desert ? -1f : snowLine, desert);
            Range(far, def, ctr, rng, segs, ringR * 0.80f, ringR * 0.88f, desert ? 35f : 55f, desert ? 75f : 125f, 17, foot, -1f, desert);
        }

        private static Material MountainMaterial(TrackDefinition def, RaceMaterials mats)
        {
            Material m = def.theme == TrackTheme.Desert ? mats.mountainMesa : mats.mountain;
            return m != null ? m : mats.vertexLit;
        }

        private static void Range(MeshKit far, TrackDefinition def, Vector3 ctr, System.Random rng, int segs, float rFront, float rRidge,
                                  float hMin, float hMax, int peaks, Color rock, float snowLine, bool mesa)
        {
            var pa = new float[peaks];
            var ph = new float[peaks];
            var pw = new float[peaks];
            for (int i = 0; i < peaks; i++)
            {
                pa[i] = (i + (float)rng.NextDouble() * 0.7f) / peaks * Mathf.PI * 2f;
                ph[i] = hMin + (float)rng.NextDouble() * (hMax - hMin);
                pw[i] = (mesa ? 0.16f : 0.13f) + (float)rng.NextDouble() * 0.14f;
            }
            float off = (float)rng.NextDouble() * 100f;
            float Detail(float th, float freq) => Mathf.PerlinNoise(off + Mathf.Cos(th) * freq + 50f, off + Mathf.Sin(th) * freq + 50f);

            // Ridge height: a soft maximum of the peaks (round bells; plateaus for mesas) over a low continuous floor.
            float Ridge(float th)
            {
                const float k = 6f;
                float sum = Mathf.Pow(hMin * (0.35f + 0.3f * Detail(th, 2.5f)), k);
                for (int i = 0; i < peaks; i++)
                {
                    float d = Mathf.DeltaAngle(th * Mathf.Rad2Deg, pa[i] * Mathf.Rad2Deg) * Mathf.Deg2Rad / pw[i];
                    float b = mesa ? 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.5f, 1.05f, Mathf.Abs(d))) : Mathf.Exp(-d * d * 1.6f);
                    sum += Mathf.Pow(ph[i] * b, k);
                }
                float h = Mathf.Pow(sum, 1f / k);
                return h * (mesa ? 1f : 0.9f + 0.2f * Detail(th, 9f));
            }

            // Profile rows from the foot (front) up to the ridge, then down the hidden back side.
            float[] ts = { 0f, 0.14f, 0.3f, 0.46f, 0.6f, 0.73f, 0.85f, 0.94f, 1f, 1.25f, 1.6f };
            int rows = ts.Length;
            float baseY = def.groundHeight - 30f;
            float depth = rRidge - rFront;
            int cols0 = segs + 1; // a duplicate seam column carries u = tiles round the ring
            float tiles = Mathf.Max(1f, Mathf.Round(Mathf.PI * 2f * rRidge / MountainTile));
            var pts = new Vector3[rows * cols0];
            var cols = new Color[rows * cols0];
            var uvs = new Vector2[rows * cols0];
            Color snow = new Color(0.95f, 0.97f, 1f);
            for (int s = 0; s < cols0; s++)
            {
                float th = s / (float)segs * Mathf.PI * 2f;
                float H = Ridge(th) + 30f;
                float tone = 0.93f + 0.14f * Detail(th, 5f);
                Vector3 dir = new Vector3(Mathf.Cos(th), 0f, Mathf.Sin(th));
                for (int r = 0; r < rows; r++)
                {
                    float t = ts[r];
                    float lift; // 0..1 of H
                    if (t <= 1f)
                        lift = mesa ? Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.05f, 0.6f, t)) * 0.97f + 0.03f * t
                                    : Mathf.Pow(Mathf.SmoothStep(0f, 1f, t), 0.85f);
                    else lift = 1f - Mathf.SmoothStep(0f, 1f, (t - 1f) / 0.6f);
                    float rad = rFront + depth * t + (Detail(th, 4f) - 0.5f) * depth * 0.5f; // ridge not a perfect circle
                    float y = baseY + H * lift;
                    pts[r * cols0 + s] = ctr + dir * rad + Vector3.up * (y - ctr.y);
                    uvs[r * cols0 + s] = new Vector2(s / (float)segs * tiles, (y - baseY) / MountainTile);
                    Color col = rock * Mathf.Lerp(0.8f, 1.06f, Mathf.Clamp01(lift)) * tone;
                    if (mesa) col *= 0.94f + 0.06f * Mathf.Sin(y * 0.16f) + 0.04f * Mathf.Sin(y * 0.41f + 1.3f); // sandstone bands
                    if (snowLine > 0f)
                    {
                        float rel = (y - baseY) / (H + 1e-3f) + (Detail(th, 14f) - 0.5f) * 0.18f;
                        float hFrac = (H - 30f) / 300f; // only tall peaks carry snow
                        col = Color.Lerp(col, snow, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(snowLine, snowLine + 0.1f, rel)) * Mathf.Clamp01((hFrac - 0.3f) * 4f));
                    }
                    col.a = 1f;
                    cols[r * cols0 + s] = col;
                }
            }
            far.Surface(pts, cols, rows, cols0, false, ctr, uvs, true);
        }

        private static float Noise(float x, float z, float scale) => Mathf.PerlinNoise(x * scale + 1000f, z * scale + 1000f);

        private static float GroundHeight(TrackDefinition def, float x, float z, Proximity prox, Vector3 center, float extent, out float trackDist)
        {
            float amp = def.theme == TrackTheme.Skyway ? 14f : def.theme == TrackTheme.Desert ? 7f : def.theme == TrackTheme.Hills ? 26f : 4f;
            float h = def.groundHeight + (Noise(x, z, 0.006f) - 0.4f) * amp + (Noise(x, z, 0.03f) - 0.5f) * amp * 0.25f;
            if (def.sea)
            {
                float dx = x - center.x, dz = z - center.z;
                float r = Mathf.Sqrt(dx * dx + dz * dz);
                float island = extent + 90f + (Noise(x, z, 0.004f) - 0.5f) * 120f;
                if (r > island) h -= (r - island) * 0.12f;
            }
            trackDist = prox.Nearest(x, z, 70f, out float ty, out bool bridge);
            float hw = def.roadHalfWidth + def.shoulderWidth;
            if (bridge && def.sea && trackDist < 70f)
            {
                // Carve a channel under coastal bridges so they span water.
                float t = Mathf.InverseLerp(30f, 70f, trackDist);
                return Mathf.Lerp(def.seaLevel - 4f, h, t * t);
            }
            if (!bridge && trackDist < 60f)
            {
                // Ground-level road: settle the ground just under it, blending back to the natural height by 60 m.
                float flat = ty - 0.6f;
                float t = Mathf.InverseLerp(hw + 4f, 60f, trackDist);
                h = Mathf.Lerp(flat, Mathf.Min(h, flat + (trackDist - hw) * 0.35f), t * t);
            }
            return h;
        }

        /// <summary>Metres per repeat of the terrain detail texture (RaceMaterials.ground).</summary>
        public const float GroundDetailTile = 5f;

        /// <summary>Metres per repeat of the mountain rock texture (RaceMaterials.mountain), round the ring and upwards.</summary>
        public const float MountainTile = 160f;

        /// <summary>
        /// Terrain: a smooth-shaded height grid (shared vertices, normals from the height field so the 4×4 chunks have
        /// no seams), colours varied per vertex with a soft sand band at the shore, and world-space UVs for the tiling
        /// detail texture.
        /// </summary>
        private static void BuildGround(TrackDefinition def, TrackPath path, RaceMaterials mats, Transform root, Proximity prox, Vector3 center, float extent, float radius)
        {
            TrackPalette c = def.palette;
            float size = radius * 2f + 900f;
            int n = 72;
            float step = size / n;
            int stride = n + 1;
            var heights = new float[stride * stride];
            float X(int i) => center.x - size * 0.5f + i * step;
            float Z(int j) => center.z - size * 0.5f + j * step;
            for (int i = 0; i <= n; i++)
            for (int j = 0; j <= n; j++)
                heights[i * stride + j] = GroundHeight(def, X(i), Z(j), prox, center, extent, out _);
            float Hh(int i, int j) => heights[Mathf.Clamp(i, 0, n) * stride + Mathf.Clamp(j, 0, n)];
            Color sand = new Color(0.93f, 0.85f, 0.62f), sandAlt = new Color(0.85f, 0.76f, 0.55f);
            Material mat = def.theme == TrackTheme.Desert && mats.groundSand != null ? mats.groundSand : mats.ground != null ? mats.ground : mats.vertexLit;
            int chunks = 4, per = n / chunks;
            for (int cx = 0; cx < chunks; cx++)
            for (int cz = 0; cz < chunks; cz++)
            {
                int vn = (per + 1) * (per + 1);
                var v = new Vector3[vn];
                var nrm = new Vector3[vn];
                var col = new Color32[vn];
                var uv = new Vector2[vn];
                for (int a = 0; a <= per; a++)
                for (int b = 0; b <= per; b++)
                {
                    int i = cx * per + a, j = cz * per + b, k = a * (per + 1) + b;
                    float x = X(i), z = Z(j), y = Hh(i, j);
                    v[k] = new Vector3(x, y, z);
                    nrm[k] = new Vector3(Hh(i - 1, j) - Hh(i + 1, j), 2f * step, Hh(i, j - 1) - Hh(i, j + 1)).normalized;
                    Color cc = Color.Lerp(c.ground, c.groundAlt, Noise(x, z, 0.02f));
                    cc *= 0.95f + 0.1f * Noise(x + 500f, z - 300f, 0.09f);
                    if (def.sea)
                    {
                        float shore = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(def.seaLevel + 3.4f, def.seaLevel + 1.4f, y));
                        cc = Color.Lerp(cc, Color.Lerp(sand, sandAlt, Noise(x, z, 0.05f)), shore);
                    }
                    cc.a = 0f;
                    col[k] = cc;
                    uv[k] = new Vector2(x / GroundDetailTile, z / GroundDetailTile);
                }
                var tris = new int[per * per * 6];
                int t = 0;
                for (int a = 0; a < per; a++)
                for (int b = 0; b < per; b++)
                {
                    int k0 = a * (per + 1) + b, k1 = k0 + 1, k2 = k0 + per + 2, k3 = k0 + per + 1;
                    // a-b-c-d order as the old Quad(a, b, cc, d): (i,j) (i,j+1) (i+1,j+1) (i+1,j)
                    tris[t++] = k0; tris[t++] = k1; tris[t++] = k2;
                    tris[t++] = k0; tris[t++] = k2; tris[t++] = k3;
                }
                var m = new Mesh { name = $"Ground{cx}{cz}" };
                m.vertices = v;
                m.normals = nrm;
                m.colors32 = col;
                m.uv = uv;
                m.uv2 = new Vector2[vn];
                m.triangles = tris;
                m.RecalculateBounds();
                m.UploadMeshData(true);
                TrackBuilder.AddRenderer(root, m.name, m, mat);
            }
        }

        private static void BuildSea(TrackDefinition def, RaceMaterials mats, Transform root, Vector3 center)
        {
            var k = new MeshKit();
            float size = 4000f;
            int n = 8;
            float step = size / n;
            for (int i = 0; i < n; i++)
            for (int j = 0; j < n; j++)
            {
                float x0 = center.x - size * 0.5f + i * step, z0 = center.z - size * 0.5f + j * step;
                Vector3 a = new Vector3(x0, def.seaLevel, z0), b = new Vector3(x0, def.seaLevel, z0 + step);
                Vector3 c = new Vector3(x0 + step, def.seaLevel, z0 + step), d = new Vector3(x0 + step, def.seaLevel, z0);
                float far = Mathf.Clamp01(new Vector2(x0 + step * 0.5f - center.x, z0 + step * 0.5f - center.z).magnitude / (size * 0.5f));
                k.Quad(a, b, c, d, Color.Lerp(def.palette.water, def.palette.water * 0.75f, far));
            }
            TrackBuilder.AddRenderer(root, "Sea", k.ToMesh("Sea"), mats.water != null ? mats.water : mats.vertexLit);
        }

        private static void Pine(MeshKit k, Vector3 p, float s, TrackPalette c, System.Random rng)
        {
            Color trunk = new Color(0.45f, 0.3f, 0.2f);
            Color leaf = Color.Lerp(c.scenery, Color.black, 0.15f + (float)rng.NextDouble() * 0.1f);
            k.Prism(p - Vector3.up * 0.5f, Vector3.up, 0.35f * s, 0.25f * s, 2.5f * s, 5, trunk);
            k.Prism(p + Vector3.up * 2f * s, Vector3.up, 2.6f * s, 0f, 4.5f * s, 6, leaf, (float)rng.NextDouble());
            k.Prism(p + Vector3.up * 4.2f * s, Vector3.up, 1.9f * s, 0f, 3.8f * s, 6, Color.Lerp(leaf, Color.white, 0.08f), (float)rng.NextDouble());
        }

        private static void RoundTree(MeshKit k, Vector3 p, float s, TrackPalette c, System.Random rng)
        {
            Color trunk = new Color(0.5f, 0.34f, 0.22f);
            Color leaf = Color.Lerp(c.scenery, new Color(0.55f, 0.78f, 0.25f), (float)rng.NextDouble() * 0.5f);
            k.Prism(p - Vector3.up * 0.5f, Vector3.up, 0.4f * s, 0.3f * s, 3f * s, 5, trunk);
            k.Blob(p + Vector3.up * 4.2f * s, new Vector3(2.8f, 2.4f, 2.8f) * s, leaf, Color.Lerp(leaf, Color.white, 0.12f), rng.Next(), 0.15f);
        }

        private static void Palm(MeshKit k, Vector3 p, float s, System.Random rng, TrackPalette c)
        {
            Color trunk = new Color(0.62f, 0.48f, 0.3f);
            Vector3 lean = new Vector3(((float)rng.NextDouble() - 0.5f) * 0.5f, 1f, ((float)rng.NextDouble() - 0.5f) * 0.5f).normalized;
            Vector3 cur = p - Vector3.up * 0.3f;
            for (int i = 0; i < 4; i++)
            {
                k.Prism(cur, lean, 0.32f * s, 0.27f * s, 2f * s, 5, i % 2 == 0 ? trunk : trunk * 0.9f);
                cur += lean * 2f * s;
            }
            Color leaf = Color.Lerp(c.scenery, new Color(0.2f, 0.65f, 0.25f), 0.5f);
            for (int f = 0; f < 6; f++)
            {
                float a = f / 6f * Mathf.PI * 2f + (float)rng.NextDouble() * 0.3f;
                Vector3 dir = new Vector3(Mathf.Cos(a), -0.35f, Mathf.Sin(a));
                Vector3 side = Vector3.Cross(dir, Vector3.up).normalized * 0.9f * s;
                Vector3 tip = cur + dir * 4.2f * s;
                Vector3 mid = cur + dir * 2f * s + Vector3.up * 0.6f * s;
                k.Tri(cur, mid + side, tip, leaf);
                k.Tri(cur, tip, mid - side, leaf * 0.9f);
                k.Tri(cur, tip, mid + side, leaf);
                k.Tri(cur, mid - side, tip, leaf * 0.9f);
            }
        }

        private static void Cactus(MeshKit k, Vector3 p, float s, TrackPalette c)
        {
            Color g = new Color(0.3f, 0.6f, 0.3f);
            k.Prism(p - Vector3.up * 0.3f, Vector3.up, 0.45f * s, 0.4f * s, 5f * s, 6, g);
            k.Prism(p + new Vector3(0.45f * s, 2f * s, 0), Vector3.right, 0.3f * s, 0.3f * s, 1.1f * s, 5, g);
            k.Prism(p + new Vector3(1.4f * s, 1.9f * s, 0), Vector3.up, 0.3f * s, 0.28f * s, 1.8f * s, 5, g);
            k.Prism(p + new Vector3(-0.45f * s, 2.8f * s, 0), Vector3.left, 0.28f * s, 0.28f * s, 0.9f * s, 5, g);
            k.Prism(p + new Vector3(-1.25f * s, 2.7f * s, 0), Vector3.up, 0.28f * s, 0.25f * s, 1.4f * s, 5, g);
        }

        /// <summary>A friendly static windmill: white tower, red cap and four sails, turned to a random heading.</summary>
        private static void Windmill(MeshKit k, Vector3 p, System.Random rng)
        {
            float s = 1f + (float)rng.NextDouble() * 0.35f;
            Color tower = new Color(0.97f, 0.95f, 0.9f), cap = new Color(0.86f, 0.28f, 0.22f), sail = new Color(0.98f, 0.97f, 0.94f), frame = new Color(0.55f, 0.4f, 0.28f);
            k.Prism(p - Vector3.up * 1f, Vector3.up, 3.6f * s, 2.3f * s, 15f * s, 8, tower);
            Vector3 top = p + Vector3.up * 14f * s;
            k.Prism(top, Vector3.up, 2.8f * s, 0f, 3.6f * s, 8, cap);
            float ang = (float)rng.NextDouble() * Mathf.PI * 2f;
            Vector3 face = new Vector3(Mathf.Cos(ang), 0f, Mathf.Sin(ang));
            Vector3 hub = top + Vector3.up * 0.8f * s + face * 2.6f * s;
            Vector3 side = Vector3.Cross(Vector3.up, face).normalized;
            float spin = (float)rng.NextDouble() * 90f;
            for (int b = 0; b < 4; b++)
            {
                float a = (spin + b * 90f) * Mathf.Deg2Rad;
                Vector3 dir = side * Mathf.Cos(a) + Vector3.up * Mathf.Sin(a);
                Vector3 perp = Vector3.Cross(face, dir).normalized;
                Vector3 r0 = hub + dir * 1.2f * s, r1 = hub + dir * 9f * s;
                Vector3 w1 = perp * 1.9f * s;
                // Double-sided sail so it reads from any angle.
                k.Quad(r0, r1, r1 + w1, r0 + w1 * 0.6f, sail);
                k.Quad(r0 + w1 * 0.6f, r1 + w1, r1, r0, sail * 0.9f);
                k.Box((hub + r1) * 0.5f, new Vector3(0.25f, 0.25f, 9f) * s, Quaternion.LookRotation(dir, face), frame); // spar
            }
            k.Prism(hub - face * 0.4f * s, face, 0.6f * s, 0.5f * s, 0.9f * s, 6, frame);
        }

        private static readonly Color[] HouseWalls = { new Color(1f, 0.95f, 0.85f), new Color(0.98f, 0.8f, 0.7f), new Color(0.75f, 0.9f, 1f), new Color(1f, 0.92f, 0.6f) };
        private static readonly Color[] HouseRoofs = { new Color(0.85f, 0.3f, 0.25f), new Color(0.25f, 0.5f, 0.8f), new Color(0.3f, 0.65f, 0.55f) };

        private static void House(MeshKit k, Vector3 p, System.Random rng)
        {
            Color wall = HouseWalls[rng.Next(HouseWalls.Length)], roof = HouseRoofs[rng.Next(HouseRoofs.Length)];
            float w = 8f + (float)rng.NextDouble() * 6f, d = 7f + (float)rng.NextDouble() * 4f, h = 5f + (float)rng.NextDouble() * 3f;
            Quaternion rot = Quaternion.Euler(0, (float)rng.NextDouble() * 360f, 0);
            k.Box(p + Vector3.up * (h * 0.5f - 0.5f), new Vector3(w, h, d), rot, wall);
            // Gable roof
            Vector3 r = rot * Vector3.right * (w * 0.55f), f = rot * Vector3.forward * (d * 0.55f), top = Vector3.up * (h - 0.5f);
            Vector3 ridge = Vector3.up * (h + 2.8f);
            Vector3 a = p + top - r - f, b = p + top - r + f, cc = p + top + r + f, dd = p + top + r - f;
            Vector3 ra = p + ridge - r, rb = p + ridge + r;
            k.Quad(a, ra, rb, dd, roof);
            k.Quad(cc, rb, ra, b, roof);
            k.Tri(a, b, ra, wall * 0.95f);
            k.Tri(cc, dd, rb, wall * 0.95f);
        }
    }
}
