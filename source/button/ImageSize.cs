using System;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace FM27Smooth;

/// <summary>
/// Chooses the resolution of the 3D image, which is then enlarged to the size of the screen: the sharpest one
/// that should still give as many frames as the screen shows. A Render Scale set by the player is kept.
/// </summary>
internal static class ImageSize
{
    // Milliseconds per frame on a Radeon 780M: a fixed part, then a part per million pixels.
    // Measured in 4K at five scales: 159, 137, 123, 107 and 75 frames per second at 50, 60, 67, 75 and 100%.
    private const double Fixed = 3.95, PerMillion = 1.13;
    private const double CloseEnough = 0.95; // 152 frames per second count as 160
    private const double Least = 0.9; // million pixels: under that, the image is too blurry

    private static float _ours; // the last value set here

    internal static float Scale(UniversalRenderPipelineAsset used, UniversalRenderPipelineAsset original)
    {
        if (Plugin.Scale.Value >= 0.4f) return Mathf.Min(Plugin.Scale.Value, 1f);
        bool custom = original.name.EndsWith("Custom"); // the only level with a Render Scale of its own
        if (custom && _ours > 0 && Mathf.Abs(used.renderScale - _ours) > 0.001f) original.renderScale = used.renderScale;
        _ours = custom && original.renderScale < 0.99f ? original.renderScale
            : (float)Choose(Screen.width, Screen.height, Screen.currentResolution.refreshRateRatio.value, Plugin.CardSpeed.Value);
        return _ours;
    }

    internal static void Forget() => _ours = 0;

    internal static double Choose(int width, int height, double rate, double speed)
    {
        double size = width * (double)height / 1e6, time = 1000 / (Math.Clamp(rate, 30, 500) * CloseEnough);
        double pixels = (time * speed - Fixed) / PerMillion;
        double least = Math.Clamp(Math.Sqrt(Least / size), 0.4, 1);
        double scale = Math.Sqrt(Math.Max(pixels, 0) / size);
        return Math.Clamp(Math.Floor(scale * 20 + 1e-6) / 20, least, 1);
    }
}
