using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace TurboRush.Platform
{
    /// <summary>
    /// Effects for the High preset only: bloom and colour grading (a global Volume with GameConfig.highQualityFx) and
    /// crisp sun shadows (the High URP asset enables them; casters opt in through <see cref="CastShadows"/>).
    /// Low and Medium (the Redmi A3 runs Low) keep post-processing and shadows off.
    /// </summary>
    public static class GraphicsEffects
    {
        public static bool High => DeviceQualityManager.Current.level >= 2;

        public static void Apply(Camera cam, Light sun, VolumeProfile profile)
        {
            bool high = High;
            if (cam != null)
            {
                cam.allowHDR = high;
                var data = cam.GetUniversalAdditionalCameraData();
                data.renderPostProcessing = high && profile != null;
                data.renderShadows = high;
                if (high && profile != null && cam.GetComponentInChildren<Volume>() == null)
                {
                    var go = new GameObject("HighQualityFx");
                    go.transform.SetParent(cam.transform, false);
                    var v = go.AddComponent<Volume>();
                    v.isGlobal = true;
                    v.sharedProfile = profile;
                }
            }
            if (sun != null)
            {
                sun.shadows = high ? LightShadows.Hard : LightShadows.None; // crisp edges from the 2048 map; fewer shader variants
                sun.shadowStrength = 0.55f; // soft, friendly shadows rather than black ones
            }
            var urp = GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            Debug.Log($"[TR Fx] high={high} post={(cam != null && cam.GetUniversalAdditionalCameraData().renderPostProcessing)} " +
                      $"pipeline={(urp != null ? urp.name : "none")} shadows={(urp != null && urp.supportsMainLightShadows)}/{(sun != null ? sun.shadows.ToString() : "none")}");
        }

        /// <summary>Lets the renderers under root cast sun shadows on High (contact-shadow quads never do).</summary>
        public static void CastShadows(GameObject root)
        {
            if (!High || root == null) return;
            foreach (MeshRenderer r in root.GetComponentsInChildren<MeshRenderer>(true))
                if (r.gameObject.name != "Shadow") r.shadowCastingMode = ShadowCastingMode.On;
        }
    }
}
