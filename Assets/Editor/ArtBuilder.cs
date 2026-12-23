using TMPro;
using TurboRush.Core;
using TurboRush.UI;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.TextCore.LowLevel;

namespace TurboRush.EditorTools
{
    /// <summary>Shaders → materials, the asphalt texture, UI sprites/icons, the TMP font and the UI skin.</summary>
    public static class ArtBuilder
    {
        public const string Mat = "Assets/Art/Materials/";
        public const string Tex = "Assets/Art/Textures/";
        public const string UiDir = "Assets/Art/UI/";
        public const string FontPath = "Assets/Art/UI/Fonts/Fredoka-SemiBold.ttf";
        public const string FontAssetPath = "Assets/Art/UI/Fonts/Fredoka SDF.asset";
        public const string FontOutlinePath = "Assets/Art/UI/Fonts/Fredoka SDF Outline.mat";

        public static Shader VertexLit => Find("TurboRush/VertexLit");
        public static Shader CarPaint => Find("TurboRush/CarPaint");

        private static Shader Find(string name)
        {
            Shader s = Shader.Find(name);
            if (s == null) throw new System.Exception("Shader not found: " + name);
            return s;
        }

        public static RaceMaterials BuildMaterials()
        {
            var m = new RaceMaterials();
            m.vertexLit = EditorAssets.Material(Mat + "TR_World.mat", VertexLit);
            m.road = EditorAssets.Material(Mat + "TR_Road.mat", VertexLit);
            m.road.SetTexture("_BaseMap", RoadTexture());
            m.road.SetColor("_BaseColor", Color.white);
            m.ground = EditorAssets.Material(Mat + "TR_Ground.mat", VertexLit);
            // Detail maps average exactly 0.9, so a 1/0.9 tint keeps the vertex colours' brightness.
            Color undo = Color.white * (1f / 0.9f);
            m.ground.SetTexture("_BaseMap", GroundDetailTexture());
            m.ground.SetColor("_BaseColor", undo);
            m.ground.SetFloat("_Macro", 0.9f);
            m.ground.SetFloat("_MacroTiling", 0.06f); // patches every ~80 m
            m.groundSand = EditorAssets.Material(Mat + "TR_GroundSand.mat", VertexLit);
            m.groundSand.SetTexture("_BaseMap", SandDetailTexture());
            m.groundSand.SetColor("_BaseColor", undo);
            m.groundSand.SetFloat("_Macro", 0.7f);
            m.groundSand.SetFloat("_MacroTiling", 0.07f);
            m.props = EditorAssets.Material(Mat + "TR_Props.mat", VertexLit);
            m.props.SetTexture("_BaseMap", PropDetailTexture());
            m.props.SetColor("_BaseColor", undo);
            m.mountain = EditorAssets.Material(Mat + "TR_Mountain.mat", VertexLit);
            m.mountain.SetTexture("_BaseMap", MountainDetailTexture());
            m.mountain.SetColor("_BaseColor", undo);
            m.mountainMesa = EditorAssets.Material(Mat + "TR_MountainMesa.mat", VertexLit);
            m.mountainMesa.SetTexture("_BaseMap", MesaDetailTexture());
            m.mountainMesa.SetColor("_BaseColor", undo);
            m.water = EditorAssets.Material(Mat + "TR_Water.mat", VertexLit);
            m.water.SetFloat("_Gloss", 0.8f);
            m.sky = EditorAssets.Material(Mat + "TR_Sky.mat", Find("TurboRush/Sky"));
            m.blobShadow = EditorAssets.Material(Mat + "TR_BlobShadow.mat", Find("TurboRush/BlobShadow"));
            m.blobShadow.SetFloat("_Strength", 0.55f);
            m.carBase = EditorAssets.Material(Mat + "TR_CarBase.mat", VertexLit);
            m.carBase.SetFloat("_Gloss", 0.55f);
            m.glow = EditorAssets.Material(Mat + "TR_Glow.mat", Find("TurboRush/Glow"));
            m.glow.SetColor("_Color", Color.white);
            m.glow.SetFloat("_Rim", 0f);
            m.bubble = EditorAssets.Material(Mat + "TR_Bubble.mat", Find("TurboRush/Glow"));
            m.bubble.SetColor("_Color", new Color(1f, 1f, 1f, 0.85f)); // tint comes from vertex colours
            m.bubble.SetFloat("_Rim", 1f);
            foreach (Material mat in new[] { m.vertexLit, m.road, m.ground, m.groundSand, m.props, m.mountain, m.mountainMesa, m.water, m.sky, m.blobShadow, m.carBase, m.glow, m.bubble }) EditorUtility.SetDirty(mat);
            return m;
        }

        /// <summary>
        /// Asphalt, 512 × 1024, tiling every 12 m along the road (and wrapping across): fine aggregate speckle, mid-scale
        /// tone patches, smoother darker wheel tracks, a few sealed cracks, and slightly worn white edge and lane lines.
        /// All noise is periodic so the tile has no seams.
        /// </summary>
        private static Texture2D RoadTexture()
        {
            const int w = 512, h = 1024;
            var t = new Texture2D(w, h, TextureFormat.RGBA32, true);
            var px = new Color[w * h];
            var rng = new System.Random(3);
            var crack = new float[w * h];
            // Sealed cracks: a few wandering dark lines (tar sealant), wrapped vertically.
            for (int k = 0; k < 7; k++)
            {
                float x = 0.12f + (float)rng.NextDouble() * 0.76f, y = (float)rng.NextDouble() * h, dir = ((float)rng.NextDouble() - 0.5f) * 0.6f;
                int len = 120 + rng.Next(220);
                for (int i = 0; i < len; i++)
                {
                    dir += ((float)rng.NextDouble() - 0.5f) * 0.25f;
                    x += dir / w;
                    y += 1f;
                    int cx = Mathf.RoundToInt(x * w), cy = Mathf.RoundToInt(y) % h;
                    for (int dx = -1; dx <= 1; dx++)
                    {
                        int xx = cx + dx;
                        if (xx >= 0 && xx < w) crack[cy * w + xx] = Mathf.Max(crack[cy * w + xx], dx == 0 ? 1f : 0.45f);
                    }
                }
            }
            for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
            {
                float u = (x + 0.5f) / w, v = (y + 0.5f) / h;
                float patches = PeriodicNoise(u, v, 6, 10, 11) * 0.6f + PeriodicNoise(u, v, 17, 30, 12) * 0.4f;
                float fine = PeriodicNoise(u, v, 128, 256, 13);
                float speck = (float)rng.NextDouble();
                float grain = 0.9f + patches * 0.12f + (fine - 0.5f) * 0.06f;
                if (speck > 0.985f) grain += 0.14f;      // light aggregate stones
                else if (speck < 0.03f) grain -= 0.1f;   // dark pits
                Color c = new Color(0.41f, 0.42f, 0.46f) * grain;
                // wheel tracks: slightly darker and smoother (polished by traffic)
                float lane = Mathf.Repeat(u * 3f, 1f);
                float track = Mathf.Max(Mathf.Clamp01(1f - Mathf.Abs(lane - 0.3f) / 0.07f), Mathf.Clamp01(1f - Mathf.Abs(lane - 0.7f) / 0.07f));
                c = Color.Lerp(c, new Color(0.37f, 0.38f, 0.42f) * (0.97f + patches * 0.05f), track * 0.6f);
                c = Color.Lerp(c, new Color(0.26f, 0.26f, 0.28f), crack[y * w + x] * 0.45f); // faint: detail, not damage
                // lines: white with a little wear (darker flecks), soft 1 px edges
                float wear = PeriodicNoise(u, v, 40, 80, 14);
                float line = Mathf.Max(Band(u, 0.0425f, 0.0175f, w), Band(u, 0.9575f, 0.0175f, w));
                if (v < 0.5f) line = Mathf.Max(line, Mathf.Max(Band(u, 1f / 3f, 0.013f, w), Band(u, 2f / 3f, 0.013f, w)) * Mathf.Clamp01(Mathf.Min(v, 0.5f - v) * h / 2f));
                Color paint = new Color(0.97f, 0.97f, 0.95f) * (wear > 0.78f ? 0.82f : 1f);
                c = Color.Lerp(c, paint, line);
                c.a = 1f;
                px[y * w + x] = c;
            }
            t.SetPixels(px);
            t.Apply();
            Texture2D saved = EditorAssets.SavePng(t, Tex + "Road_Asphalt.png", false, default, true, TextureWrapMode.Repeat, 1024);
            var imp = (TextureImporter)AssetImporter.GetAtPath(Tex + "Road_Asphalt.png");
            imp.anisoLevel = 2;
            imp.filterMode = FilterMode.Trilinear;
            imp.SaveAndReimport();
            return saved;
        }

        /// <summary>
        /// Grass detail, 256², tiling every SceneryBuilder.GroundDetailTile m: soft clumps, darker tufts,
        /// short light and dark blade strokes and a few bright flecks (clover). Grey, so the vertex colours tint it per track.
        /// </summary>
        private static Texture2D GroundDetailTexture()
        {
            const int n = 256;
            var g = new float[n * n];
            var rng = new System.Random(5);
            for (int y = 0; y < n; y++)
            for (int x = 0; x < n; x++)
            {
                float u = (x + 0.5f) / n, v = (y + 0.5f) / n;
                float clumps = PeriodicNoise(u, v, 5, 5, 21) * 0.55f + PeriodicNoise(u, v, 13, 13, 22) * 0.45f;
                float tufts = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.55f, 0.8f, PeriodicNoise(u, v, 29, 29, 24)));
                float fine = PeriodicNoise(u, v, 64, 64, 23) * 0.6f + (float)rng.NextDouble() * 0.4f;
                g[y * n + x] = 0.72f + clumps * 0.26f + fine * 0.1f - tufts * 0.12f;
            }
            // Blade strokes: short, mostly upright lines (seen from above they read as grain).
            for (int k = 0; k < 2600; k++)
            {
                float x = (float)rng.NextDouble() * n, y = (float)rng.NextDouble() * n;
                float a = ((float)rng.NextDouble() - 0.5f) * 2.2f, len = 3f + (float)rng.NextDouble() * 6f;
                float d = rng.NextDouble() < 0.5 ? 0.09f : -0.08f;
                for (float t = 0; t < len; t += 0.7f)
                {
                    int px = ((int)(x + Mathf.Sin(a) * t) % n + n) % n, py = ((int)(y + Mathf.Cos(a) * t) % n + n) % n;
                    g[py * n + px] += d * (1f - t / len * 0.5f);
                }
            }
            for (int k = 0; k < 90; k++) Dot(g, n, rng.Next(n), rng.Next(n), 1.4f, 0.22f);
            return SaveGrey(g, n, n, Tex + "Ground_Detail.png", 0.9f);
        }

        /// <summary>Desert sand, 256²: wind ripples (warped so they wander), soft drift patches and fine grain.</summary>
        private static Texture2D SandDetailTexture()
        {
            const int n = 256;
            var g = new float[n * n];
            var rng = new System.Random(6);
            for (int y = 0; y < n; y++)
            for (int x = 0; x < n; x++)
            {
                float u = (x + 0.5f) / n, v = (y + 0.5f) / n;
                float warp = PeriodicNoise(u, v, 3, 3, 31) * 1.6f + PeriodicNoise(u, v, 7, 7, 32) * 0.5f;
                float ph = (v * 11f + warp) % 1f;
                float ripple = ph < 0.7f ? ph / 0.7f : (1f - ph) / 0.3f; // gentle windward slope, steep lee
                float drift = PeriodicNoise(u, v, 4, 4, 33);
                g[y * n + x] = 0.8f + ripple * 0.13f + drift * 0.08f + ((float)rng.NextDouble() - 0.5f) * 0.07f;
            }
            return SaveGrey(g, n, n, Tex + "Sand_Detail.png", 0.9f);
        }

        /// <summary>
        /// Desert mesa cliffs, 256², tiling every SceneryBuilder.MountainTile m: sharp vertical gullies and
        /// ridges running down the cliffs, faint horizontal strata and coarse grain.
        /// </summary>
        private static Texture2D MesaDetailTexture()
        {
            const int n = 256;
            var g = new float[n * n];
            var rng = new System.Random(7);
            for (int y = 0; y < n; y++)
            for (int x = 0; x < n; x++)
            {
                float u = (x + 0.5f) / n, v = (y + 0.5f) / n;
                float wob = PeriodicNoise(u, v, 6, 3, 41) * 0.08f;
                float a = PeriodicNoise(u + wob, v, 24, 3, 42), b = PeriodicNoise(u + wob, v, 52, 5, 43);
                float gully = 1f - Mathf.Abs(a * 2f - 1f); // crest lines
                float fineG = 1f - Mathf.Abs(b * 2f - 1f);
                float strata = PeriodicNoise(u, v, 2, 36, 44);
                float patch = PeriodicNoise(u, v, 5, 5, 45);
                g[y * n + x] = 0.66f + gully * 0.2f + fineG * 0.1f + strata * 0.08f + patch * 0.08f + ((float)rng.NextDouble() - 0.5f) * 0.025f;
            }
            return SaveGrey(g, n, n, Tex + "Mesa_Detail.png", 0.9f);
        }

        /// <summary>
        /// Green/alpine slopes, 256², tiling every SceneryBuilder.MountainTile m: patchy scrub and scree with short,
        /// soft gullies (not the long cliff streaks of the mesas) and fine grain.
        /// </summary>
        private static Texture2D MountainDetailTexture()
        {
            const int n = 256;
            var g = new float[n * n];
            for (int y = 0; y < n; y++)
            for (int x = 0; x < n; x++)
            {
                float u = (x + 0.5f) / n, v = (y + 0.5f) / n;
                float wob = PeriodicNoise(u, v, 8, 8, 61) * 0.06f;
                float gully = 1f - Mathf.Abs(PeriodicNoise(u + wob, v, 22, 9, 62) * 2f - 1f);
                float patch = PeriodicNoise(u, v, 6, 6, 63) * 0.6f + PeriodicNoise(u, v, 15, 15, 64) * 0.4f;
                float fine = PeriodicNoise(u, v, 40, 40, 65) * 0.6f + PeriodicNoise(u, v, 80, 80, 66) * 0.4f;
                // Smooth noise only: per-texel grain turns blocky when the texture is magnified on the near slopes.
                g[y * n + x] = 0.74f + patch * 0.18f + gully * 0.1f + fine * 0.06f;
            }
            return SaveGrey(g, n, n, Tex + "Mountain_Detail.png", 0.9f);
        }

        /// <summary>Prop surface, 256², tiling every 2.5 m: mottled blotches (bark, leaves, stone, render) and fine grain.</summary>
        private static Texture2D PropDetailTexture()
        {
            const int n = 256;
            var g = new float[n * n];
            var rng = new System.Random(8);
            for (int y = 0; y < n; y++)
            for (int x = 0; x < n; x++)
            {
                float u = (x + 0.5f) / n, v = (y + 0.5f) / n;
                float blot = PeriodicNoise(u, v, 7, 7, 51) * 0.5f + PeriodicNoise(u, v, 18, 18, 52) * 0.35f + PeriodicNoise(u, v, 40, 40, 53) * 0.15f;
                float cell = 1f - Mathf.Abs(PeriodicNoise(u, v, 12, 12, 54) * 2f - 1f);
                g[y * n + x] = 0.78f + blot * 0.17f - Mathf.SmoothStep(0.85f, 1f, cell) * 0.08f + ((float)rng.NextDouble() - 0.5f) * 0.06f;
            }
            return SaveGrey(g, n, n, Tex + "Prop_Detail.png", 0.9f);
        }

        private static void Dot(float[] g, int n, int cx, int cy, float r, float add)
        {
            int ri = Mathf.CeilToInt(r);
            for (int dy = -ri; dy <= ri; dy++)
            for (int dx = -ri; dx <= ri; dx++)
            {
                float f = 1f - Mathf.Sqrt(dx * dx + dy * dy) / (r + 0.5f);
                if (f <= 0f) continue;
                int x = ((cx + dx) % n + n) % n, y = ((cy + dy) % n + n) % n;
                g[y * n + x] += add * f;
            }
        }

        /// <summary>Saves a grey tiling detail map rescaled so its mean is exactly <paramref name="mean"/> (materials divide it out).</summary>
        private static Texture2D SaveGrey(float[] g, int w, int h, string path, float mean)
        {
            double sum = 0;
            foreach (float f in g) sum += f;
            float k = mean / (float)(sum / g.Length);
            var px = new Color[g.Length];
            for (int i = 0; i < g.Length; i++) { float c = Mathf.Clamp01(g[i] * k); px[i] = new Color(c, c, c, 1f); }
            var t = new Texture2D(w, h, TextureFormat.RGBA32, true);
            t.SetPixels(px);
            t.Apply();
            Texture2D saved = EditorAssets.SavePng(t, path, false, default, true, TextureWrapMode.Repeat, Mathf.Max(w, h));
            var imp = (TextureImporter)AssetImporter.GetAtPath(path);
            imp.anisoLevel = 1;
            imp.filterMode = FilterMode.Trilinear;
            imp.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        /// <summary>Anti-aliased band of half-width hw around centre c (u in 0..1, texture width px).</summary>
        private static float Band(float u, float c, float hw, int px) => Mathf.Clamp01((hw - Mathf.Abs(u - c)) * px + 0.5f);

        /// <summary>Value noise in 0..1 that wraps every cx × cy lattice cells (so textures tile seamlessly).</summary>
        private static float PeriodicNoise(float u, float v, int cx, int cy, int seed)
        {
            float x = u * cx, y = v * cy;
            int x0 = Mathf.FloorToInt(x), y0 = Mathf.FloorToInt(y);
            float fx = x - x0, fy = y - y0;
            fx = fx * fx * (3f - 2f * fx);
            fy = fy * fy * (3f - 2f * fy);
            float H(int i, int j)
            {
                i = ((i % cx) + cx) % cx; j = ((j % cy) + cy) % cy;
                uint k = (uint)(i * 73856093 ^ j * 19349663 ^ seed * 83492791);
                k ^= k >> 13; k *= 0x5bd1e995; k ^= k >> 15;
                return (k & 0xFFFF) / 65535f;
            }
            return Mathf.Lerp(Mathf.Lerp(H(x0, y0), H(x0 + 1, y0), fx), Mathf.Lerp(H(x0, y0 + 1), H(x0 + 1, y0 + 1), fx), fy);
        }

        public const string HighFxPath = "Assets/Settings/TR_HighQualityFx.asset";

        /// <summary>
        /// Post-processing for the High preset (GraphicsEffects): bloom only on really bright pixels (headlights, the sun,
        /// power-up glows: the threshold sits above sunlit white), a neutral tonemap that keeps the toy palette, a touch
        /// more contrast and saturation, and a soft vignette. The asset is referenced from GameConfig so builds keep it.
        /// </summary>
        public static VolumeProfile BuildHighQualityFx()
        {
            if (AssetDatabase.LoadAssetAtPath<VolumeProfile>(HighFxPath) != null) AssetDatabase.DeleteAsset(HighFxPath);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, HighFxPath);
            T Add<T>() where T : VolumeComponent
            {
                T c = profile.Add<T>(true);
                c.name = typeof(T).Name;
                AssetDatabase.AddObjectToAsset(c, profile);
                return c;
            }
            var bloom = Add<Bloom>();
            bloom.threshold.value = 1.15f;
            bloom.intensity.value = 0.6f;
            bloom.scatter.value = 0.6f;
            bloom.highQualityFiltering.value = false;
            bloom.downscale.value = BloomDownscaleMode.Quarter;
            var tone = Add<Tonemapping>();
            tone.mode.value = TonemappingMode.Neutral;
            var grade = Add<ColorAdjustments>();
            grade.contrast.value = 8f;
            grade.saturation.value = 10f;
            var vig = Add<Vignette>();
            vig.intensity.value = 0.16f;
            vig.smoothness.value = 0.45f;
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            return profile;
        }

        public static UISkin BuildUISkin()
        {
            UISkin skin = EditorAssets.LoadOrCreateSO<UISkin>("Assets/ScriptableObjects/UISkin.asset");
            skin.font = Font();
            skin.fontOutline = FontOutline(skin.font);
            skin.rounded = Sprite("UI_Rounded", 128, p => IconPainter.Box(p, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), 0.3f), new Vector4(44, 44, 44, 44));
            skin.circle = Sprite("UI_Circle", 128, p => IconPainter.Circle(p, new Vector2(0.5f, 0.5f), 0.48f), Vector4.zero);
            skin.softCircle = SoftCircle();
            skin.gradient = Gradient();
            skin.icons = new Sprite[(int)Icon.Count];
            for (int i = 0; i < (int)Icon.Count; i++) skin.icons[i] = Sprite("Icon_" + (Icon)i, 128, IconPainter.For((Icon)i), Vector4.zero);
            EditorUtility.SetDirty(skin);
            return skin;
        }

        private static Sprite Sprite(string name, int size, IconPainter.Sdf sdf, Vector4 border)
        {
            string path = UiDir + "Sprites/" + name + ".png";
            EditorAssets.SavePng(IconPainter.Render(size, sdf, Color.white), path, true, border, false, TextureWrapMode.Clamp, 256);
            return AssetDatabase.LoadAssetAtPath<Sprite>(path);
        }

        private static Sprite SoftCircle()
        {
            const int s = 128;
            var t = new Texture2D(s, s, TextureFormat.RGBA32, false);
            for (int y = 0; y < s; y++)
            for (int x = 0; x < s; x++)
            {
                float d = new Vector2((x + 0.5f) / s - 0.5f, (y + 0.5f) / s - 0.5f).magnitude * 2f;
                t.SetPixel(x, y, new Color(1, 1, 1, Mathf.SmoothStep(1f, 0f, d)));
            }
            t.Apply();
            string path = UiDir + "Sprites/UI_SoftCircle.png";
            EditorAssets.SavePng(t, path, true);
            return AssetDatabase.LoadAssetAtPath<Sprite>(path);
        }

        private static Sprite Gradient()
        {
            const int w = 8, h = 64;
            var t = new Texture2D(w, h, TextureFormat.RGBA32, false);
            for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++) t.SetPixel(x, y, new Color(1, 1, 1, Mathf.Pow(y / (h - 1f), 1.5f)));
            t.Apply();
            string path = UiDir + "Sprites/UI_Gradient.png";
            EditorAssets.SavePng(t, path, true);
            return AssetDatabase.LoadAssetAtPath<Sprite>(path);
        }

        public static TMP_FontAsset Font()
        {
            var fa = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontAssetPath);
            if (fa != null) return fa;
            var font = AssetDatabase.LoadAssetAtPath<Font>(FontPath);
            if (font == null) throw new System.Exception("Font missing at " + FontPath);
            fa = TMP_FontAsset.CreateFontAsset(font, 90, 9, GlyphRenderMode.SDFAA, 1024, 1024, AtlasPopulationMode.Dynamic, true);
            fa.name = "Fredoka SDF";
            AssetDatabase.CreateAsset(fa, FontAssetPath);
            fa.material.name = "Fredoka SDF Material";
            AssetDatabase.AddObjectToAsset(fa.material, fa);
            foreach (Texture2D t in fa.atlasTextures)
            {
                t.name = "Fredoka SDF Atlas";
                AssetDatabase.AddObjectToAsset(t, fa);
            }
            fa.TryAddCharacters(" !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~•★");
            EditorUtility.SetDirty(fa);
            AssetDatabase.SaveAssets();
            return fa;
        }

        private static Material FontOutline(TMP_FontAsset fa)
        {
            Material m = AssetDatabase.LoadAssetAtPath<Material>(FontOutlinePath);
            if (m == null)
            {
                m = new Material(fa.material) { name = "Fredoka SDF Outline" };
                AssetDatabase.CreateAsset(m, FontOutlinePath);
            }
            m.shader = fa.material.shader;
            m.CopyPropertiesFromMaterial(fa.material);
            m.EnableKeyword("OUTLINE_ON");
            m.SetFloat("_OutlineWidth", 0.22f);
            m.SetColor("_OutlineColor", new Color(0.05f, 0.08f, 0.2f, 1f));
            m.SetFloat("_FaceDilate", 0.12f);
            m.EnableKeyword("UNDERLAY_ON");
            m.SetColor("_UnderlayColor", new Color(0f, 0f, 0.1f, 0.45f));
            m.SetFloat("_UnderlayOffsetY", -0.9f);
            m.SetFloat("_UnderlaySoftness", 0.3f);
            EditorUtility.SetDirty(m);
            return m;
        }
    }
}
