using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace FM27Smooth;

/// <summary>
/// In Custom, the player's own Render Scale. The other levels have none: the sharpest image that should still
/// give as many frames as the screen shows. It is then enlarged to the size of the screen.
/// </summary>
internal static class ImageSize
{
    // Milliseconds per frame on a Radeon 780M: a fixed part, then a part per million pixels.
    // From measures in 4K, at scales from 46 to 75%.
    private const double Fixed = 3.25, PerMillion = 1.7;
    private const double CloseEnough = 0.98; // 157 frames per second count as 160
    private const double Least = 0.9; // million pixels: under that, the image is too blurry

    internal static float Scale(UniversalRenderPipelineAsset original)
    {
        if (Plugin.Scale.Value >= 0.4f) return Mathf.Min(Plugin.Scale.Value, 1f);
        if (original.name.EndsWith("Custom")) return original.renderScale;
        return Fitted(Automatic(Plugin.Sharper.Value), Rate(Plugin.Sharper.Value));
    }

    private const int Seconds = 3;
    private const float Step = 0.02f, Smallest = 0.87f; // of the size expected
    private static readonly List<float> Times = new();
    private static float _less, _expected, _since;
    private static int _easy, _back;

    /// <summary>Called for each frame.</summary>
    internal static void Frame(float time) { if (Times.Count < 5000) Times.Add(time); }

    /// <summary>A new match starts from the size expected.</summary>
    internal static void Again() { _less = _expected = 0; _easy = _back = 0; Times.Clear(); }

    /// <summary>
    /// Some stadiums and hours of the day are heavier than others. When the match stays under the rate of the
    /// screen for a few seconds, the image is made a little smaller.
    /// </summary>
    private static float Fitted(float expected, double rate)
    {
        float now = Time.unscaledTime;
        if (expected != _expected) { Again(); _expected = expected; _since = now + 12; } // the match has just appeared: not at its pace yet
        float size = Mathf.Max(expected * Smallest, expected - _less);
        if (now < _since) Times.Clear();
        if (now < _since + Seconds) return size;
        _since = now;
        if (Times.Count < 30) { Times.Clear(); return size; }
        Times.Sort();
        float middle = Times[Times.Count / 2];
        Times.Clear();
        if (middle > 1 / (rate * 0.95))
        {
            _easy = 0;
            if (expected - _less > expected * Smallest) _less += Step;
        }
        else if (_less > 0 && _back < 3 && ++_easy >= 4)
        {
            // Only a heavy moment: a larger image is tried again, a few times at most.
            _easy = 0;
            _back++;
            _less = Mathf.Max(0, _less - Step);
        }
        return Mathf.Max(expected * Smallest, expected - _less);
    }

    /// <summary>In Custom the player has Render Scale; and a full size image cannot be sharper.</summary>
    internal static bool CanBeSharper(string level) =>
        Plugin.Scale.Value < 0.4f && !level.EndsWith("Custom") && Automatic(true) > Automatic(false);

    private static double Rate(bool sharper)
    {
        double rate = Screen.currentResolution.refreshRateRatio.value;
        return sharper ? Math.Min(rate, Math.Max(60, rate * 0.75)) : rate;
    }

    private static float Automatic(bool sharper) =>
        (float)Choose(Screen.width, Screen.height, Rate(sharper), Plugin.CardSpeed.Value);

    internal static double Choose(int width, int height, double rate, double speed)
    {
        double size = width * (double)height / 1e6, time = 1000 / (Math.Clamp(rate, 30, 500) * CloseEnough);
        double pixels = (time * speed - Fixed) / PerMillion;
        double least = Math.Clamp(Math.Sqrt(Least / size), 0.4, 1);
        double scale = Math.Sqrt(Math.Max(pixels, 0) / size);
        if (scale >= 0.9) return 1; // a barely smaller image is only blurrier
        return Math.Clamp(Math.Floor(scale * 100 + 1e-6) / 100, least, 1);
    }
}
