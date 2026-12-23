using System.Collections.Generic;
using TurboRush.Track;
using UnityEditor;
using UnityEngine;

namespace TurboRush.EditorTools
{
    /// <summary>
    /// Converts the Blender props (Art/Props/Props.fbx, objects "Prop_&lt;id&gt;") into standalone readable meshes and the
    /// PropLibrary. Positions are taken relative to the FBX root, so each prop keeps its origin at the centre of its base.
    /// </summary>
    public static class PropBuilder
    {
        public const string SourceFolder = "Assets/Art/Models/Props/Source/";
        private const string Fbx = SourceFolder + "Props.fbx";
        private const string MeshDir = "Assets/Art/Models/Props/";
        public const string LibraryPath = "Assets/ScriptableObjects/PropLibrary.asset";

        public static PropLibrary Build()
        {
            AssetDatabase.ImportAsset(Fbx, ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
            var src = AssetDatabase.LoadAssetAtPath<GameObject>(Fbx);
            if (src == null) throw new System.Exception("Missing " + Fbx + " (run Tools/setup.sh, which copies Art/Props/Props.fbx)");
            var meshes = new Dictionary<string, Mesh>();
            foreach (MeshFilter mf in src.GetComponentsInChildren<MeshFilter>(true))
            {
                string id = mf.name.StartsWith("Prop_") ? mf.name.Substring(5) : mf.name;
                Mesh m = Convert(mf, src.transform, "Prop_" + id, id == "gantry_tower");
                m = meshes[id] = EditorAssets.SaveMesh(m, MeshDir + "Prop_" + id + ".asset");
                Bounds b = m.bounds;
                Debug.Log($"[TR] Prop {id}: {m.triangles.Length / 3} tris, size {b.size.x:0.0} × {b.size.y:0.0} × {b.size.z:0.0} m, base y {b.min.y:0.00}");
            }
            var lib = EditorAssets.LoadOrCreateSO<PropLibrary>(LibraryPath);
            Mesh[] Take(params string[] ids)
            {
                var r = new Mesh[ids.Length];
                for (int i = 0; i < ids.Length; i++)
                    if (!meshes.TryGetValue(ids[i], out r[i])) throw new System.Exception("Props.fbx has no Prop_" + ids[i]);
                return r;
            }
            lib.trees = Take("tree_a", "tree_b", "tree_c");
            lib.pines = Take("pine_a", "pine_b");
            lib.palms = Take("palm_a", "palm_b");
            lib.cacti = Take("cactus_a", "cactus_b");
            lib.rocks = Take("rock_a", "rock_b", "rock_c");
            lib.bushes = Take("bush_a");
            lib.houses = Take("house_cottage", "house_tall");
            lib.huts = Take("house_hut");
            lib.windmill = Take("windmill")[0];
            lib.gantryTower = Take("gantry_tower")[0];
            lib.gantryBeam = Take("gantry_beam")[0];
            EditorUtility.SetDirty(lib);
            AssetDatabase.SaveAssets();
            return lib;
        }

        private static Mesh Convert(MeshFilter mf, Transform root, string name, bool lightsToMinusZ)
        {
            Mesh s = mf.sharedMesh;
            Matrix4x4 m = root.worldToLocalMatrix * mf.transform.localToWorldMatrix;
            if (lightsToMinusZ)
            {
                // The start lights are the saturated green lamp; turn the post so they face -Z whatever the axis conversion did.
                Vector3[] pv = s.vertices;
                Color32[] pc = s.colors32;
                Vector3 sum = Vector3.zero;
                int cnt = 0;
                for (int i = 0; i < pv.Length; i++)
                    if (pc[i].g > 150 && pc[i].r < 120) { sum += m.MultiplyPoint3x4(pv[i]); cnt++; }
                if (cnt == 0) throw new System.Exception(name + ": start lights not found");
                Vector3 dir = sum / cnt;
                dir.y = 0f;
                m = Matrix4x4.Rotate(Quaternion.Euler(0f, Vector3.SignedAngle(dir, Vector3.back, Vector3.up), 0f)) * m; // yaw only, never flips it over
            }
            Vector3[] v = s.vertices, n = s.normals;
            Color32[] c = s.colors32;
            if (c == null || c.Length != v.Length) throw new System.Exception(name + ": no vertex colours in Props.fbx");
            if (n == null || n.Length != v.Length) throw new System.Exception(name + ": no normals in Props.fbx");
            for (int i = 0; i < v.Length; i++)
            {
                v[i] = m.MultiplyPoint3x4(v[i]);
                n[i] = m.MultiplyVector(n[i]).normalized;
            }
            int[] t = s.triangles;
            if (m.determinant < 0f)
                for (int i = 0; i < t.Length; i += 3) (t[i + 1], t[i + 2]) = (t[i + 2], t[i + 1]);
            var o = new Mesh { name = name };
            o.SetVertices(v);
            o.SetNormals(n);
            o.SetColors(c);
            o.SetTriangles(t, 0);
            o.RecalculateBounds();
            return o;
        }
    }
}
