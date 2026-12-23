using NUnit.Framework;
using TurboRush.Core;
using TurboRush.Platform;
using TurboRush.Track;
using UnityEditor;
using UnityEngine;

namespace TurboRush.Tests
{
    /// <summary>
    /// Geometry the Redmi A3 (Low preset) has to draw: every track built with the race builders at Low, with the Blender
    /// props and with the old primitive props for comparison. Draw calls stay the same (props merge into the chunks).
    /// </summary>
    public class SceneryBudgetTests
    {
        private const int LowTriangleBudget = 120000; // whole track + scenery (the camera sees a fraction at a time)

        private static (int tris, int verts, int renderers) Count(Transform root)
        {
            int t = 0, v = 0, r = 0;
            foreach (MeshFilter mf in root.GetComponentsInChildren<MeshFilter>())
            {
                Mesh m = mf.sharedMesh;
                if (m == null) continue;
                for (int s = 0; s < m.subMeshCount; s++) t += (int)m.GetIndexCount(s) / 3;
                v += m.vertexCount;
                r++;
            }
            return (t, v, r);
        }

        [Test]
        public void LowPresetSceneryStaysWithinBudget()
        {
            var cfg = AssetDatabase.LoadAssetAtPath<GameConfig>("Assets/Resources/GameConfig.asset");
            Assert.NotNull(cfg, "run setup first");
            QualityProfile q = QualityProfile.For(0);
            foreach (TrackDefinition def in cfg.tracks)
            {
                TrackPath path = def.BuildPath();
                var withProps = new GameObject("with").transform;
                var without = new GameObject("without").transform;
                try
                {
                    TrackBuilder.Build(def, path, cfg.materials, q, withProps, cfg.props);
                    SceneryBuilder.Build(def, path, cfg.materials, q, withProps, out _, out _, cfg.props);
                    TrackBuilder.Build(def, path, cfg.materials, q, without);
                    SceneryBuilder.Build(def, path, cfg.materials, q, without, out _, out _);
                    var a = Count(withProps);
                    var b = Count(without);
                    Debug.Log($"[TR Budget] {def.id} Low: Blender props {a.tris} tris / {a.verts} verts / {a.renderers} renderers; " +
                              $"primitives {b.tris} tris / {b.verts} verts / {b.renderers} renderers");
                    Assert.LessOrEqual(a.tris, LowTriangleBudget, def.id);
                    Assert.LessOrEqual(a.renderers, b.renderers + 1, def.id + ": props must not add draw calls (only the shadow mesh)");
                }
                finally
                {
                    foreach (MeshFilter mf in withProps.GetComponentsInChildren<MeshFilter>()) Object.DestroyImmediate(mf.sharedMesh);
                    foreach (MeshFilter mf in without.GetComponentsInChildren<MeshFilter>()) Object.DestroyImmediate(mf.sharedMesh);
                    Object.DestroyImmediate(withProps.gameObject);
                    Object.DestroyImmediate(without.gameObject);
                }
            }
        }
    }
}
