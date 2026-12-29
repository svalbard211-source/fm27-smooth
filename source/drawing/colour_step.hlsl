// The colour step of the image: glow, vignette and colour tables as the game does them, plus smooth edges,
// sharpness and exposure in the same pass, so one full-screen pass less.
// The switch asks for the extra part with the size of the colour table: 33 instead of the game's 32.
// 34 asks for smooth edges only.
cbuffer G : register(b0) { float4 c[147]; };
Texture2D<float4> t : register(t0);
#if GLOW
Texture2D<float4> glow : register(t1);
Texture2D<float4> table_ : register(t2);
Texture2D<float4> user_table : register(t3);
#else
Texture2D<float4> table_ : register(t1);
Texture2D<float4> user_table : register(t2);
#endif
SamplerState s : register(s0);
float4 cl(float4 v) { return v / (v + 0.15); }
float un(float2 uv) { float g = t.SampleLevel(s, uv, 0).g; return g / (g + 0.15); }
float3 lookup(Texture2D<float4> T, float3 v, float3 p)   // v: 0 to 1
{
    v.z *= p.z; float b = floor(v.z);
    float2 uv = v.xy * p.z * p.xy + p.xy * 0.5; uv.x += b * p.y;
    return lerp(T.SampleLevel(s, uv, 0).rgb, T.SampleLevel(s, uv + float2(p.y, 0), 0).rgb, v.z - b);
}
float3 image(float2 uv, float sharp)
{
    float2 i = c[132].xy;
    float4 A = t.GatherGreen(s, uv + 0.5 * i), B = t.GatherGreen(s, uv - 0.5 * i);   // x bottom left, y bottom right, z top right, w top left
    float gm = A.w, vh = max(max(A.x, A.z), max(B.x, B.z)), vb = min(min(A.x, A.z), min(B.x, B.z));
    float4 a = cl(A), b = cl(B);
    float lm = a.w, ls = a.x, le = a.z, lse = a.y, lo = b.x, ln = b.z, lno = b.w;
    float high = max(lm, max(max(ln, ls), max(lo, le))), low = min(lm, min(min(ln, ls), min(lo, le))), range_ = high - low;
    [branch] if (range_ > max(THRESHOLD, high * RELATIVE))
    {
        float lne = un(uv + float2(i.x, -i.y)), lso = un(uv + float2(-i.x, i.y));
        float h = abs(lno + lso - 2 * lo) + 2 * abs(ln + ls - 2 * lm) + abs(lne + lse - 2 * le);
        float v = abs(lno + lne - 2 * ln) + 2 * abs(lo + le - 2 * lm) + abs(lso + lse - 2 * ls);
        bool horizontal = h >= v;
        float l1 = horizontal ? ln : lo, l2 = horizontal ? ls : le, step_ = horizontal ? i.y : i.x;
        float g1 = abs(l1 - lm), g2 = abs(l2 - lm), g = max(g1, g2) * 0.25, lb = 0.5 * ((g1 >= g2 ? l1 : l2) + lm);
        if (g1 >= g2) step_ = -step_;
        float2 d = horizontal ? float2(i.x, 0) : float2(0, i.y), q = uv + (horizontal ? float2(0, step_ * 0.5) : float2(step_ * 0.5, 0));
        float2 k = float2(1, 1); float e1 = un(q - d) - lb, e2 = un(q + d) - lb;
        static const float P[4] = { 1.5, 2, 4, 8 };
        [unroll] for (int n = 0; n < STEPS; n++)
        {
            bool f1 = abs(e1) >= g, f2 = abs(e2) >= g;
            [branch] if (f1 && f2) break;
            if (!f1) { k.x += P[n]; e1 = un(q - d * k.x) - lb; }
            if (!f2) { k.y += P[n]; e2 = un(q + d * k.y) - lb; }
        }
        bool good = ((k.x < k.y ? e1 : e2) < 0) != (lm - lb < 0);
        float shift = good ? 0.5 - min(k.x, k.y) / (k.x + k.y) : 0;
        float z = smoothstep(0, 1, saturate(abs((2 * (ln + ls + lo + le) + lno + lne + lso + lse) / 12 - lm) / range_));
        shift = max(shift, z * z * SOFTEN);
        return t.SampleLevel(s, uv + (horizontal ? float2(0, shift * step_) : float2(shift * step_, 0)), 0).rgb;
    }
    // sharpness on the brightness, never beyond the neighbours: no halo
    float n = clamp(gm + (4 * gm - A.x - A.z - B.x - B.z) * sharp, min(gm, vb), max(gm, vh));
    return t.SampleLevel(s, uv, 0).rgb * clamp((n + 1e-4) / (gm + 1e-4), 0.5, 2);
}
float4 main(float4 p : SV_Position, float2 uv : TEXCOORD0) : SV_Target
{
    bool extra = c[137].z > 31.5, ours = extra && c[137].z < 32.5;
    float3 o; float al = 1;
    [branch] if (extra) o = image(uv, ours ? SHARP : 0);
    else { float4 m = t.SampleLevel(s, min(uv, c[28].xy - c[132].xy * 0.5), c[4].x); o = m.rgb; al = saturate(m.a); }
#if GLOW
    o += glow.SampleLevel(s, min(uv, c[28].xy - c[136].xy * 0.5), 0).rgb * c[139].x * c[139].yzw;
#endif
    float3 raw = o;
    [branch] if (c[146].z > 0)
    {
        float2 d = abs(uv - c[146].xy) * c[146].z; d.x *= c[145].w;
        o *= lerp(c[145].xyz, 1, pow(saturate(1 - dot(d, d)), c[146].w));
    }
    o = lookup(table_, saturate(log2(max(o * c[137].w * 5.555556 + 0.047996, 1e-5)) * 0.0735 + 0.386036), c[137].xyz);
    [branch] if (c[138].w > 0)
    {
        o = saturate(o);
        float3 g = o <= 0.0031308 ? o * 12.92321 : 1.055 * pow(o, 1 / 2.4) - 0.055;
        g = lerp(g, lookup(user_table, g, c[138].xyz), c[138].w);
        o = g <= 0.04045 ? g / 12.92 : pow(abs((g + 0.055) / 1.055), 2.4);
    }
    if (ours) o = o * GAIN / (1 + o * (GAIN - 1)); else if (!extra) o = lerp(raw, o, al);
    return float4(o, al);
}
