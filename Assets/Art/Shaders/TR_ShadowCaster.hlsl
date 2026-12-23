// Shared ShadowCaster pass body for the Turbo Rush shaders (used only on the High preset, where the URP asset enables
// main-light shadows). Include after the pass's own UnityPerMaterial CBUFFER so the SRP Batcher stays compatible.
#ifndef TR_SHADOW_CASTER_INCLUDED
#define TR_SHADOW_CASTER_INCLUDED
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"

float3 _LightDirection;

struct TRShadowAttributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; UNITY_VERTEX_INPUT_INSTANCE_ID };

float4 TRShadowVert(TRShadowAttributes i) : SV_POSITION
{
    UNITY_SETUP_INSTANCE_ID(i);
    float3 p = TransformObjectToWorld(i.positionOS.xyz);
    float3 n = TransformObjectToWorldNormal(i.normalOS);
    float4 c = TransformWorldToHClip(ApplyShadowBias(p, n, _LightDirection));
#if UNITY_REVERSED_Z
    c.z = min(c.z, UNITY_NEAR_CLIP_VALUE);
#else
    c.z = max(c.z, UNITY_NEAR_CLIP_VALUE);
#endif
    return c;
}

half4 TRShadowFrag() : SV_Target { return 0; }
#endif
