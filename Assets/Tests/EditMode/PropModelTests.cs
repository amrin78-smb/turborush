using NUnit.Framework;
using TurboRush.Track;
using UnityEditor;
using UnityEngine;

namespace TurboRush.Tests
{
    /// <summary>The Blender scenery props (Tools/Blender/props.py) as converted by PropBuilder.</summary>
    public class PropModelTests
    {
        private static PropLibrary Lib()
        {
            var lib = AssetDatabase.LoadAssetAtPath<PropLibrary>("Assets/ScriptableObjects/PropLibrary.asset");
            Assert.NotNull(lib, "run setup first");
            Assert.IsTrue(lib.IsComplete);
            return lib;
        }

        private static void Check(Mesh m, int budget, bool grounded, bool tinted)
        {
            Assert.IsTrue(m.isReadable, m.name + " readable (stamped at race load)");
            PropMesh p = PropMesh.From(m);
            Assert.LessOrEqual(p.T.Length / 3, budget, m.name + " triangle budget");
            Bounds b = m.bounds;
            if (grounded)
            {
                Assert.That(b.min.y, Is.InRange(-0.7f, 0.1f), m.name + " origin at its base");
                Assert.Less(Mathf.Abs(b.center.x), b.extents.x * 0.6f + 0.5f, m.name + " centred in x");
                Assert.Less(Mathf.Abs(b.center.z), b.extents.z * 0.6f + 0.5f, m.name + " centred in z");
            }
            bool anyTint = false;
            foreach (Color32 c in p.C) if (c.a > 191) anyTint = true;
            Assert.AreEqual(tinted, anyTint, m.name + " palette-tinted parts");
            foreach (Vector3 n in p.N) Assert.AreEqual(1f, n.magnitude, 0.01f, m.name + " unit normals");
        }

        [Test]
        public void PropsAreUprightGroundedTintedAndWithinBudget()
        {
            PropLibrary lib = Lib();
            foreach (Mesh m in lib.trees) Check(m, 220, true, true);
            foreach (Mesh m in lib.pines) Check(m, 160, true, true);
            foreach (Mesh m in lib.palms) Check(m, 280, true, true);
            foreach (Mesh m in lib.cacti) Check(m, 240, true, false);
            foreach (Mesh m in lib.rocks) Check(m, 340, true, true);
            foreach (Mesh m in lib.bushes) Check(m, 140, true, true);
            foreach (Mesh m in lib.houses) Check(m, 460, true, true);
            foreach (Mesh m in lib.huts) Check(m, 460, true, true);
            Check(lib.windmill, 620, true, false);
            Check(lib.gantryTower, 240, true, true);
            Check(lib.gantryBeam, 320, false, true);
            Assert.Greater(lib.windmill.bounds.size.y, 18f, "windmill is tall (Y up)");
            Assert.AreEqual(1f, lib.gantryBeam.bounds.size.x, 0.05f, "beam is 1 m wide so it can be stretched across the road");
        }

        /// <summary>Ambient occlusion is baked into the colours: a tree canopy must be darker underneath than on top.</summary>
        [Test]
        public void AmbientOcclusionIsBakedIntoTheColours()
        {
            PropMesh p = PropMesh.From(Lib().trees[0]);
            float lo = 1e9f, hi = -1e9f, top = 0, bottom = 0;
            int nt = 0, nb = 0;
            for (int i = 0; i < p.V.Length; i++) if (p.C[i].a > 191) { lo = Mathf.Min(lo, p.V[i].y); hi = Mathf.Max(hi, p.V[i].y); }
            for (int i = 0; i < p.V.Length; i++)
            {
                if (p.C[i].a <= 191) continue;
                float lum = (p.C[i].r + p.C[i].g + p.C[i].b) / 3f;
                if (p.V[i].y > hi - (hi - lo) * 0.2f) { top += lum; nt++; }
                else if (p.V[i].y < lo + (hi - lo) * 0.2f) { bottom += lum; nb++; }
            }
            Assert.Greater(nt, 0); Assert.Greater(nb, 0);
            Debug.Log($"[TR] Tree canopy brightness: top {top / nt:0}, underside {bottom / nb:0}");
            Assert.Greater(top / nt, bottom / nb * 1.3f, "underside darker than the top");
        }

        /// <summary>The start lights on the gantry posts face -Z, i.e. back towards the cars on the grid.</summary>
        [Test]
        public void GantryStartLightsFaceTheGrid()
        {
            PropMesh p = PropMesh.From(Lib().gantryTower);
            float z = 0; int n = 0;
            for (int i = 0; i < p.V.Length; i++) if (p.C[i].g > 150 && p.C[i].r < 120) { z += p.V[i].z; n++; }
            Assert.Greater(n, 0);
            Assert.Less(z / n, -0.3f);
        }

        [Test]
        public void StampKeepsNormalsInStepAndTintsByAlpha()
        {
            PropLibrary lib = Lib();
            var k = new MeshKit();
            k.Box(Vector3.zero, Vector3.one, Quaternion.identity, Color.red); // flat part first, then a stamp
            k.Stamp(PropMesh.From(lib.trees[0]), Matrix4x4.TRS(new Vector3(5, 0, 0), Quaternion.Euler(0, 40, 0), Vector3.one * 1.3f), Color.green, Color.blue);
            k.Box(Vector3.up * 3, Vector3.one, Quaternion.identity, Color.red);   // and after
            Assert.AreEqual(k.V.Count, k.N.Count);
            Mesh m = k.ToMesh("t");
            Assert.AreEqual(m.vertexCount, m.normals.Length);
            Assert.AreEqual(0f, Vector3.Distance(m.normals[0], m.normals[1]), 1e-4f, "box face normal kept flat");
            bool green = false;
            foreach (Color32 c in k.C) if (c.g > 60 && c.r < 10 && c.b < 10) green = true;
            Assert.IsTrue(green, "leaves take tint A");
            Object.DestroyImmediate(m);
        }
    }
}
