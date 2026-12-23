// "Premium toy car" shader for the smooth car models: TurboRush/VertexLit's lighting plus a glossy clear coat.
// Per vertex: colour, paint mask (alpha -> _Paint), emission (UV2.x) and finish (UV2.y): 0 matte, 0..1 clear-coat
// strength (paint, glass), 2 chrome (rims, exhausts).
// Reflections come from a procedural environment (sky gradient, a bright horizon band, ground) driven by the track
// palette through global colours set by RaceEnvironment, so no cubemap, reflection probe or extra texture is needed.
// One pass, no shadows, no additional lights, SRP-Batcher compatible.
Shader "TurboRush/CarPaint"
{
    Properties
    {
        _BaseColor ("Tint", Color) = (1,1,1,1)
        _Paint ("Paint (vertex alpha mask)", Color) = (1,1,1,1)
        _Gloss ("Sun highlight", Range(0,2)) = 1
        _Coat ("Clear-coat reflection", Range(0,1)) = 0.75
        _Emission ("Emission strength", Range(0,3)) = 1.2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half4 _Paint;
                half _Gloss;
                half _Coat;
                half _Emission;
            CBUFFER_END

            // Set by RaceEnvironment from the track palette (zero = not set: fall back to a daytime sky).
            half4 _TR_EnvTop;
            half4 _TR_EnvHorizon;
            half4 _TR_EnvGround;

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                half4 color : COLOR;
                float2 uv2 : TEXCOORD1;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                half4 color : COLOR;
                float3 normalWS : TEXCOORD0;
                float3 positionWS : TEXCOORD1;
                half3 fogEmitFinish : TEXCOORD2;
                UNITY_VERTEX_OUTPUT_STEREO
            };

            Varyings vert(Attributes i)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                VertexPositionInputs p = GetVertexPositionInputs(i.positionOS.xyz);
                o.positionCS = p.positionCS;
                o.positionWS = p.positionWS;
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                o.color = i.color;
                o.fogEmitFinish = half3(ComputeFogFactor(p.positionCS.z), i.uv2.x, i.uv2.y);
                return o;
            }

            half3 Environment(half3 r)
            {
                half set = step(0.001h, dot(_TR_EnvTop.rgb, half3(1, 1, 1)));
                half3 top = lerp(half3(0.16h, 0.45h, 0.92h), _TR_EnvTop.rgb, set);
                half3 hor = lerp(half3(0.72h, 0.88h, 1.0h), _TR_EnvHorizon.rgb, set);
                half3 gnd = lerp(half3(0.36h, 0.66h, 0.30h), _TR_EnvGround.rgb, set);
                half y = r.y;
                half3 sky = lerp(hor, top, saturate(y * 1.8h));
                half3 below = lerp(hor * 0.8h, gnd * 0.55h, saturate(-y * 5.0h));
                half3 env = y >= 0.0h ? sky : below;
                // A soft bright band just above the horizon: the classic "studio light" streak along a car's flanks.
                env += hor * (0.55h * exp2(-abs(y - 0.06h) * 28.0h));
                return env;
            }

            half4 frag(Varyings i) : SV_Target
            {
                half3 albedo = _BaseColor.rgb * i.color.rgb * lerp(half3(1, 1, 1), _Paint.rgb, i.color.a);
                half3 n = normalize(i.normalWS);
                half3 v = normalize(GetWorldSpaceViewDir(i.positionWS));
                #if defined(_MAIN_LIGHT_SHADOWS) || defined(_MAIN_LIGHT_SHADOWS_CASCADE)
                Light L = GetMainLight(TransformWorldToShadowCoord(i.positionWS)); // High preset only
                #else
                Light L = GetMainLight();
                #endif
                half ndl = saturate(dot(n, L.direction) * 0.6h + 0.4h) * L.shadowAttenuation;
                half3 diffuse = albedo * (SampleSH(n) + L.color * ndl);

                half finish = i.fogEmitFinish.z;
                half chrome = saturate(finish - 1.0h);
                half coat = saturate(finish) * (1.0h - chrome) * _Coat;
                half ndv = saturate(dot(n, v));
                half3 env = Environment(reflect(-v, n));
                half fresnel = 0.06h + 0.94h * pow(1.0h - ndv, 4.0h);

                // Chrome is the environment tinted by its base colour; paint and glass get a Fresnel clear coat.
                half3 col = lerp(diffuse, albedo * env * 1.6h + diffuse * 0.15h, chrome);
                col = lerp(col, env, coat * fresnel);
                half3 h = normalize(L.direction + v);
                half nh = saturate(dot(n, h));
                half shine = saturate(finish);
                col += L.color * (pow(nh, 160.0h) * 2.2h + pow(nh, 18.0h) * 0.12h) * shine * _Gloss;

                col = lerp(col, albedo * _Emission, saturate(i.fogEmitFinish.y));
                col = MixFog(col, i.fogEmitFinish.x);
                return half4(col, 1);
            }
            ENDHLSL
        }
        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0 Cull Back
            HLSLPROGRAM
            #pragma vertex TRShadowVert
            #pragma fragment TRShadowFrag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half4 _Paint;
                half _Gloss;
                half _Coat;
                half _Emission;
            CBUFFER_END
            #include "TR_ShadowCaster.hlsl"
            ENDHLSL
        }
    }
    FallBack Off
}
