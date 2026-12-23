// Soft contact shadow under cars (multiply blend; analytic falloff, no texture). Each quad picks its shape in UV2.x
// (0 = rounded rectangle for the body footprint, 1 = round patch under a tyre) and its strength in UV2.y.
Shader "TurboRush/BlobShadow"
{
    Properties { _Strength ("Strength", Range(0,1)) = 0.5 }
    SubShader
    {
        Tags { "Queue"="Transparent-50" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "IgnoreProjector"="True" }
        Blend DstColor Zero
        ZWrite Off
        Offset -1, -1
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial) half _Strength; CBUFFER_END
            struct A { float4 positionOS : POSITION; float2 uv : TEXCOORD0; float2 uv2 : TEXCOORD1; };
            struct V { float4 positionCS : SV_POSITION; float2 uv : TEXCOORD0; half2 shape : TEXCOORD1; };
            V vert(A i) { V o; o.positionCS = TransformObjectToHClip(i.positionOS.xyz); o.uv = i.uv * 2 - 1; o.shape = half2(i.uv2); return o; }
            half4 frag(V i) : SV_Target
            {
                float2 q = i.uv * i.uv;
                half rect = 1 - sqrt(sqrt(q.x * q.x + q.y * q.y));   // superellipse (n = 4): a soft rounded rectangle
                half round = 1 - sqrt(q.x + q.y);
                half r = saturate(lerp(rect, round, i.shape.x));
                half a = smoothstep(0, lerp(0.75h, 0.6h, i.shape.x), r) * i.shape.y * _Strength;
                return half4(1 - a, 1 - a, 1 - a, 1);
            }
            ENDHLSL
        }
    }
    FallBack Off
}
