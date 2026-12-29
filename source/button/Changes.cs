using System;
using FM.Graphics;
using HarmonyLib;
using UnityEngine;

namespace FM27Smooth;

/// <summary>
/// The game changes its render settings in place: another Graphics Quality, the Render Scale, the shadows.
/// Just before, it gets its own settings back, so the player's choices never land in our copy. The copy is
/// made again on the next frame.
/// </summary>
internal static class Changes
{
    private static readonly string[] Names =
    {
        "SetCurrentQualityTier", "SetGameContextQualityOverrideInternal", "RestorePreviousGameContextQualityOverrideInternal",
        "ApplyRenderScale", "SetMeshSettings", "SetShadowSettings", "TrySetFrameRate", "PreviewMSAA", "set_MSAA",
        "SetColorblindFeature", "SetRadiantGIFeature", "SetUmbraFeature",
    };

    internal static bool Watched { get; private set; }
    internal static bool Happened;

    internal static void Watch()
    {
        try
        {
            var harmony = new Harmony("fm27smooth");
            var before = new HarmonyMethod(typeof(Changes), nameof(Before));
            foreach (var method in AccessTools.GetDeclaredMethods(typeof(QualitySettings)))
                if (method.Name == "SetQualityLevel") harmony.Patch(method, before);
            foreach (var name in Names) harmony.Patch(AccessTools.Method(typeof(URPQualityManager), name), before);
            Watched = true;
        }
        catch (Exception e) { Plugin.Logger.LogError("This version of the game is not supported yet. " + e); }
    }

    private static void Before()
    {
        if (!Look.Applied) return;
        try { Look.GiveBack(); } catch (Exception e) { Plugin.Logger.LogError(e); }
        Happened = true;
    }
}
