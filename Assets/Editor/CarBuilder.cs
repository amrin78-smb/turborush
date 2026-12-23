using System.Collections.Generic;
using TurboRush.Core;
using TurboRush.Track;
using TurboRush.Vehicle;
using UnityEditor;
using UnityEngine;

namespace TurboRush.EditorTools
{
    /// <summary>
    /// Builds the eight car prefabs from the Blender models (Art/Cars/&lt;id&gt;/Car_&lt;id&gt;.fbx, made by Tools/Blender or Kimi).
    /// Each FBX part is converted into the game's one-material vertex-colour format: colour per material slot (Paint
    /// faces carry the paint mask so the car material recolours them, lights glow via UV2.x). The low-poly cars are
    /// flat-shaded with TurboRush/VertexLit; "detailed" cars keep the model's smooth normals, get a surface finish per
    /// slot (UV2.y) and use TurboRush/CarPaint (glossy clear coat, chrome rims).
    /// Prefab: root (RacerView, LODGroup) ▸ Body (leans) ▸ Wheel_FL/FR/RL/RR (spin, front ones steer) + Body_LOD1, and Shadow.
    /// </summary>
    public static class CarBuilder
    {
        public const string SourceFolder = "Assets/Art/Models/Vehicles/Source";
        public static readonly string[] WheelNames = { "Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR" };

        private struct Spec
        {
            public string id, name;
            public CarBodyStyle style;
            public Color paint, accent;
            public int stars;
            public bool detailed;
            public Spec(string id, string name, CarBodyStyle s, string p, string a, int stars, bool detailed = false)
            {
                this.id = id; this.name = name; style = s; this.stars = stars; this.detailed = detailed;
                ColorUtility.TryParseHtmlString(p, out paint);
                ColorUtility.TryParseHtmlString(a, out accent);
            }
        }

        // Colours are the art-brief colours (Docs/ArtBriefs/KimiCarPrompts), so the models and the game agree.
        private static readonly Spec[] Specs =
        {
            new Spec("blaze", "Blaze", CarBodyStyle.Wedge, "#ED291F", "#FFFFFF", 0, detailed: true),
            new Spec("zoom", "Zoom", CarBodyStyle.Bubble, "#1A73F5", "#FFD91A", 1, detailed: true),
            new Spec("sunny", "Sunny", CarBodyStyle.Muscle, "#FFCC14", "#1F1F26", 2, detailed: true),
            new Spec("mint", "Mint", CarBodyStyle.Wedge, "#2ECC85", "#FFFFFF", 4, detailed: true),
            new Spec("grape", "Grape", CarBodyStyle.Bubble, "#8F4CEB", "#FF99E6", 5, detailed: true),
            new Spec("tango", "Tango", CarBodyStyle.Muscle, "#FF7A14", "#FFFFFF", 7, detailed: true),
            new Spec("frost", "Frost", CarBodyStyle.Wedge, "#E6F2FF", "#26A6FF", 8, detailed: true),
            new Spec("bolt", "Bolt", CarBodyStyle.Bubble, "#FF5CA8", "#33E6FF", 9, detailed: true),
        };

        /// <summary>Fixed colours of the shared material slots (sRGB hex from the art brief).</summary>
        private static readonly Dictionary<string, string> SlotColors = new Dictionary<string, string>
        {
            { "Trim", "#26262E" }, { "Glass", "#1F2B47" }, { "Tyre", "#1A1A1F" }, { "Rim", "#8C93A3" },
            { "HeadLight", "#FFF7D6" }, { "TailLight", "#FF2A1F" }, { "Glow", "#33E6FF" },
        };

        public static CarDefinition[] BuildAll(RaceMaterials mats)
        {
            var defs = new List<CarDefinition>();
            foreach (Spec sp in Specs)
            {
                string fbx = $"{SourceFolder}/Car_{sp.id}.fbx";
                AssetDatabase.ImportAsset(fbx, ImportAssetOptions.ForceUpdate); // applies CarModelImport settings
                var model = AssetDatabase.LoadAssetAtPath<GameObject>(fbx);
                if (model == null) throw new System.Exception("Car model missing: " + fbx + " (run Tools/setup.sh, which copies Art/Cars/*/Car_*.fbx)");

                Material mat = EditorAssets.Material($"Assets/Art/Materials/Cars/Car_{sp.id}.mat", sp.detailed ? ArtBuilder.CarPaint : ArtBuilder.VertexLit);
                if (mat.shader != (sp.detailed ? ArtBuilder.CarPaint : ArtBuilder.VertexLit)) mat.shader = sp.detailed ? ArtBuilder.CarPaint : ArtBuilder.VertexLit;
                mat.CopyPropertiesFromMaterial(mats.carBase);
                mat.SetColor("_Paint", sp.paint);
                mat.SetFloat("_Gloss", sp.detailed ? 1f : 0.55f);
                if (sp.detailed) mat.SetFloat("_Coat", 0.75f);
                EditorUtility.SetDirty(mat);

                GameObject prefab = Prefab(sp, model, mat, mats.blobShadow);
                CarDefinition def = EditorAssets.LoadOrCreateSO<CarDefinition>($"Assets/ScriptableObjects/Cars/Car_{sp.id}.asset");
                def.id = sp.id;
                def.displayName = sp.name;
                def.bodyStyle = sp.style;
                def.paint = sp.paint;
                def.accent = sp.accent;
                def.unlockStars = sp.stars;
                def.prefab = prefab;
                def.detailedModel = sp.detailed;
                def.tuning = CarTuning.Default; // equal performance: cars are cosmetic (fair, no pay-to-win)
                EditorUtility.SetDirty(def);
                defs.Add(def);
            }
            AssetDatabase.SaveAssets();
            return defs.ToArray();
        }

        private static GameObject Prefab(Spec sp, GameObject model, Material mat, Material shadowMat)
        {
            string dir = "Assets/Art/Models/Vehicles/" + sp.id;
            Transform src = model.transform;
            var root = new GameObject("Car_" + sp.id);
            var body = new GameObject("Body");
            body.transform.SetParent(root.transform, false);

            // The game's cars face +Z with their left at -X. The FBX importer's axis conversion can turn or mirror the model,
            // so derive the correction from where the named wheels landed (a mirror also flips the triangle winding).
            Vector3 fl = src.InverseTransformPoint(Find(src, "Wheel_FL").position), rl = src.InverseTransformPoint(Find(src, "Wheel_RL").position);
            Matrix4x4 face = Matrix4x4.Scale(new Vector3(fl.x < 0f ? 1f : -1f, 1f, fl.z > rl.z ? 1f : -1f));

            var lod0 = new List<Renderer>();
            Mesh bodyMesh = EditorAssets.SaveMesh(Convert(Find(src, "Body"), src, face, Vector3.zero, sp, "Body"), $"{dir}/Car_{sp.id}_Body.asset");
            lod0.Add(AddRenderer(body.transform, bodyMesh, mat));

            var wheels = new Transform[4];
            float radius = 0f;
            for (int i = 0; i < 4; i++)
            {
                Transform w = Find(src, WheelNames[i]);
                Vector3 centre = face.MultiplyPoint3x4(src.InverseTransformPoint(w.position));
                Mesh wm = EditorAssets.SaveMesh(Convert(w, src, face, centre, sp, WheelNames[i]), $"{dir}/Car_{sp.id}_{WheelNames[i]}.asset");
                var go = new GameObject(WheelNames[i]);
                go.transform.SetParent(body.transform, false);
                go.transform.localPosition = centre;
                lod0.Add(AddRenderer(go.transform, wm, mat));
                wheels[i] = go.transform;
                radius = Mathf.Max(radius, centre.y);
            }

            var lodGo = new GameObject("Body_LOD1");
            lodGo.transform.SetParent(body.transform, false);
            Mesh lodMesh = EditorAssets.SaveMesh(Convert(Find(src, "Body_LOD1"), src, face, Vector3.zero, sp, "LOD1"), $"{dir}/Car_{sp.id}_LOD1.asset");
            Renderer lod1 = AddRenderer(lodGo.transform, lodMesh, mat);

            var group = root.AddComponent<LODGroup>();
            group.SetLODs(new[]
            {
                new LOD(0.10f, lod0.ToArray()),   // full model while the car is more than 10 % of the screen height
                new LOD(0.006f, new[] { lod1 }),  // simplified model further away, culled when tiny
            });
            group.RecalculateBounds();

            var shadow = new GameObject("Shadow");
            shadow.transform.SetParent(root.transform, false);
            shadow.transform.localPosition = new Vector3(0, 0.04f, 0);
            Mesh shadowMesh = EditorAssets.SaveMesh(ShadowMesh(bodyMesh.bounds, wheels, radius, $"Car_{sp.id}_Shadow"), $"{dir}/Car_{sp.id}_Shadow.asset");
            shadow.AddComponent<MeshFilter>().sharedMesh = shadowMesh;
            var smr = shadow.AddComponent<MeshRenderer>();
            smr.sharedMaterial = shadowMat;
            Lean(smr);

            var renderers = new List<Renderer>(lod0) { lod1 };
            var view = root.AddComponent<RacerView>();
            view.Bind(body.transform, shadow.transform, renderers.ToArray(), wheels, radius);
            string path = $"Assets/Prefabs/Vehicles/Car_{sp.id}.prefab";
            EditorAssets.EnsureFolder("Assets/Prefabs/Vehicles");
            GameObject prefab = PrefabUtility.SaveAsPrefabAsset(root, path);
            Object.DestroyImmediate(root);
            return prefab;
        }

        private static Transform Find(Transform t, string name)
        {
            if (t.name == name) return t;
            foreach (Transform c in t)
            {
                Transform f = Find(c, name);
                if (f != null) return f;
            }
            if (t.parent == null) throw new System.Exception($"{t.name}: part '{name}' not found in the car model");
            return null;
        }

        private static MeshRenderer AddRenderer(Transform t, Mesh mesh, Material mat)
        {
            t.gameObject.AddComponent<MeshFilter>().sharedMesh = mesh;
            var mr = t.gameObject.AddComponent<MeshRenderer>();
            mr.sharedMaterial = mat;
            Lean(mr);
            return mr;
        }

        /// <summary>
        /// Converts an FBX part into a vertex-colour mesh in car space (relative to <paramref name="origin"/>): colour from
        /// the material slot name, paint mask on Paint, emission on lights. Flat-shaded (one vertex per triangle corner)
        /// unless <paramref name="smooth"/>, which keeps the model's normals, adds the surface finish and welds the vertices.
        /// </summary>
        public static Mesh Convert(Transform part, Transform car, Matrix4x4 face, Vector3 origin, Color accent, string name, bool smooth = false)
        {
            var mf = part.GetComponent<MeshFilter>();
            var mr = part.GetComponent<MeshRenderer>();
            if (mf == null || mr == null || mf.sharedMesh == null) throw new System.Exception(part.name + " has no mesh");
            Mesh src = mf.sharedMesh;
            Matrix4x4 m = face * car.worldToLocalMatrix * part.localToWorldMatrix;
            Vector3[] v = src.vertices;
            Vector3[] nrm = src.normals;
            if (smooth && (nrm == null || nrm.Length != v.Length)) throw new System.Exception(part.name + " has no normals");
            var kit = new MeshKit();
            Material[] slots = mr.sharedMaterials;
            for (int s = 0; s < src.subMeshCount; s++)
            {
                string slot = s < slots.Length && slots[s] != null ? slots[s].name.Split('.')[0].Split(' ')[0] : "Trim";
                Color col = SlotColor(slot, accent, out bool paint, out bool glow);
                kit.PaintMask = paint;
                kit.Emission = glow ? 1f : 0f;
                kit.Finish = smooth ? SlotFinish(slot) : 0f;
                int[] tris = src.GetTriangles(s);
                bool flip = face.determinant < 0f;
                for (int i = 0; i < tris.Length; i += 3)
                {
                    int ia = tris[i], ib = tris[i + 1], ic = tris[i + 2];
                    if (flip) { int t = ib; ib = ic; ic = t; }
                    Vector3 a = m.MultiplyPoint3x4(v[ia]) - origin, b = m.MultiplyPoint3x4(v[ib]) - origin, c = m.MultiplyPoint3x4(v[ic]) - origin;
                    if (!smooth) { kit.Tri(a, b, c, col); continue; }
                    // m is a rotation plus an optional mirror (no non-uniform scale), so it maps normals directly.
                    kit.TriN(a, b, c, m.MultiplyVector(nrm[ia]).normalized, m.MultiplyVector(nrm[ib]).normalized, m.MultiplyVector(nrm[ic]).normalized, col);
                }
            }
            Mesh mesh = kit.ToMesh(name);
            return smooth ? Weld(mesh) : mesh;
        }

        /// <summary>Surface finish per material slot for TurboRush/CarPaint: 0 matte, 0..1 clear coat, 2 chrome.</summary>
        public static float SlotFinish(string slot)
        {
            switch (slot)
            {
                case "Paint": case "Accent": case "Glass": case "HeadLight": case "TailLight": return 1f;
                case "Rim": return 2f;
                case "Trim": return 0.3f;
                default: return 0f; // Tyre, Glow
            }
        }

        /// <summary>Merges vertices that are identical in every attribute (smooth meshes share most corners).</summary>
        private static Mesh Weld(Mesh src)
        {
            Vector3[] v = src.vertices, n = src.normals;
            Color32[] c = src.colors32;
            var uv2 = new List<Vector2>();
            src.GetUVs(1, uv2);
            int[] t = src.triangles;
            var index = new Dictionary<(Vector3, Vector3, Color32, Vector2), int>();
            var V = new List<Vector3>(); var N = new List<Vector3>(); var C = new List<Color32>(); var U = new List<Vector2>();
            var remap = new int[v.Length];
            for (int i = 0; i < v.Length; i++)
            {
                var key = (v[i], n[i], c[i], uv2[i]);
                if (!index.TryGetValue(key, out int j))
                {
                    j = V.Count; index[key] = j;
                    V.Add(v[i]); N.Add(n[i]); C.Add(c[i]); U.Add(uv2[i]);
                }
                remap[i] = j;
            }
            for (int i = 0; i < t.Length; i++) t[i] = remap[t[i]];
            var m = new Mesh { name = src.name };
            m.SetVertices(V);
            m.SetNormals(N);
            m.SetColors(C);
            m.SetUVs(1, U);
            m.SetTriangles(t, 0);
            m.RecalculateBounds();
            Object.DestroyImmediate(src);
            return m;
        }

        private static Mesh Convert(Transform part, Transform car, Matrix4x4 face, Vector3 origin, Spec sp, string name) =>
            Convert(part, car, face, origin, sp.accent, $"Car_{sp.id}_{name}", sp.detailed);

        public static Color SlotColor(string slot, Color accent, out bool paint, out bool glow)
        {
            paint = slot == "Paint";
            glow = slot == "HeadLight" || slot == "TailLight" || slot == "Glow";
            Color c = Color.white;
            if (slot == "Accent") c = accent;
            else if (SlotColors.TryGetValue(slot, out string hex)) ColorUtility.TryParseHtmlString(hex, out c);
            // Vertex colours are used as-is by the shader (linear project), so convert the sRGB brief colours.
            return paint ? Color.white : c.linear;
        }

        private static void Lean(MeshRenderer r)
        {
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            r.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
        }

        /// <summary>
        /// Soft ground shadow fitted to the car: a rounded-rectangle shadow of the body's footprint plus a darker contact
        /// patch under each tyre (TurboRush/BlobShadow, multiply blend; UV2 = shape 0 rectangle / 1 round, strength).
        /// Five quads, ten triangles.
        /// </summary>
        private static Mesh ShadowMesh(Bounds body, Transform[] wheels, float radius, string name)
        {
            var v = new List<Vector3>(); var uv = new List<Vector2>(); var uv2 = new List<Vector2>(); var t = new List<int>();
            void Quad(Vector3 c, float hx, float hz, float shape, float strength)
            {
                int i = v.Count;
                v.Add(c + new Vector3(-hx, 0, -hz)); v.Add(c + new Vector3(-hx, 0, hz)); v.Add(c + new Vector3(hx, 0, hz)); v.Add(c + new Vector3(hx, 0, -hz));
                uv.Add(new Vector2(0, 0)); uv.Add(new Vector2(0, 1)); uv.Add(new Vector2(1, 1)); uv.Add(new Vector2(1, 0));
                for (int k = 0; k < 4; k++) uv2.Add(new Vector2(shape, strength));
                t.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
            }
            Quad(new Vector3(body.center.x, 0, body.center.z), body.extents.x + 0.22f, body.extents.z + 0.28f, 0f, 0.85f);
            foreach (Transform w in wheels)
                Quad(new Vector3(w.localPosition.x, 0, w.localPosition.z), 0.3f, radius * 1.05f, 1f, 0.6f);
            var m = new Mesh { name = name };
            m.SetVertices(v); m.SetUVs(0, uv); m.SetUVs(1, uv2); m.SetTriangles(t, 0);
            var n = new Vector3[v.Count];
            for (int k = 0; k < n.Length; k++) n[k] = Vector3.up;
            m.normals = n;
            m.RecalculateBounds();
            return m;
        }
    }
}
