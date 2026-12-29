// The last step of the image: one reading per pixel, pulled towards the nearest point so that the enlarged
// image stays sharp.
Texture2D<float4> image : register(t0);
SamplerState smooth_ : register(s0);
float4 main(float4 p : SV_Position, float2 uv : TEXCOORD0) : SV_Target
{
    float2 n; image.GetDimensions(n.x, n.y);
    float2 x = uv * n - 0.5, f = frac(x);
    f = lerp(f, f * f * (3 - 2 * f), SHARP);
    float3 o = image.SampleLevel(smooth_, (floor(x) + f + 0.5) / n, 0).rgb;
    o = o * GAIN / (1 + o * (GAIN - 1));
#if SRGB
    o = o <= 0.0031308 ? o * 12.92 : 1.055 * pow(abs(o), 1 / 2.4) - 0.055;
#endif
    return float4(o, 1);
}
