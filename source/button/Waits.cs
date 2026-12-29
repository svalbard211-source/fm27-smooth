using System;
using FM.GamePlugin;
using FM.UI;
using HarmonyLib;
using SI.Bindable;
using SI.Core;
using UnityEngine;
using Object = UnityEngine.Object;
using Step = FM.UI.ContinueManagerModule._ProcessingCardCoroutine_d__161;

namespace FM27Smooth;

/// <summary>
/// Two waits of the game that nothing needs. The card shown while days go by stays three seconds even when the work
/// is over: it now closes once the screens behind it are ready, and never later than the game would. The opening
/// videos are passed the way a key press does. The game works out and loads the same things as before.
/// </summary>
internal static class Waits
{
    private const int MinimumTime = 3; // the step of the card where the game waits its three seconds
    private static readonly Il2CppSystem.Collections.Generic.List<Panel> Open = new();
    private static WaitForSecondsRealtime _wait;
    private static ContinueManagerModule _continue;
    private static PanelManager _panels;
    private static bool _watching;
    private static float _calm;
    private static int _video = -1;

    internal static void Frame()
    {
        if (!Plugin.On.Value) return;
        if (Plugin.SkipIntro.Value) Intro();
        if (!Plugin.ShorterWaits.Value) return;
        if (!_watching)
        {
            _watching = true;
            new Harmony("fm27smooth").Patch(AccessTools.Method(typeof(Step), nameof(Step.MoveNext)),
                postfix: new HarmonyMethod(typeof(Waits), nameof(AfterStep)));
        }
        if (_wait == null) return;
        float now = Time.realtimeSinceStartup;
        if (!Ready()) { _calm = now; return; }
        if (now - _calm < Mathf.Max(Plugin.CardMargin.Value, 0.3f)) return;
        _wait.m_WaitUntilTime = 0; // the wait ends on the next frame, the game does the rest
        _wait = null;
    }

    internal static void Forget() => _wait = null;

    /// <summary>
    /// The work is over, the data has arrived and no screen is opening, moving or closing. A message asked for
    /// earlier than that can stay empty.
    /// </summary>
    private static bool Ready()
    {
        if (_continue == null || _continue.IsInProcessingCardState) return false;
        var data = GameSubsystems.Get<GameInteropSubsystem>();
        if (data == null || data.HasUnansweredOpens) return false;
        if (_panels == null) _panels = Object.FindFirstObjectByType<PanelManager>();
        if (_panels == null || _panels.m_numClosingPanels > 0) return false;
        Open.Clear();
        _panels.GetAllOpenPanels(Open);
        for (int i = 0; i < Open.Count; i++)
            if (Open[i].IsTransitioning || Open[i].CurrentState is Panel.State.Initialising or Panel.State.Binding) return false;
        return true;
    }

    private static void AfterStep(Step __instance)
    {
        try
        {
            _wait = null;
            if (__instance.__1__state != MinimumTime) return;
            _continue = __instance.__4__this;
            _wait = __instance.__2__current?.TryCast<WaitForSecondsRealtime>();
            _calm = Time.realtimeSinceStartup;
        }
        catch (Exception e) { _wait = null; Plugin.Logger.LogError(e); }
    }

    /// <summary>Same conditions as the game's own key: a video it lets you pass, once all were seen, the next one ready.</summary>
    private static void Intro()
    {
        var intro = SplashScreenController.s_instance;
        if (intro == null || !intro.m_canSkipVideos || intro.m_videoListSkippable == null) return;
        int video = intro.m_currentVideoIndex;
        if (video < 0 || video == _video || video >= intro.m_videoListSkippable.Count || !intro.m_videoListSkippable[video]) return;
        var next = intro.m_bufferingVideoPlayer;
        if (next == null || next.clip == null || !next.isPrepared) return;
        _video = video;
        intro.MoveToNextVideo();
    }
}
