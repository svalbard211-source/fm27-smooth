using System;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using BepInEx.Unity.IL2CPP;
using UnityEngine;

namespace FM27Smooth;

[BepInPlugin("fm27smooth", "FM27 Smooth", "1.1.0")]
public sealed class Plugin : BasePlugin
{
    internal static ManualLogSource Logger;
    internal static string Folder;
    internal static ConfigEntry<bool> On;
    internal static ConfigEntry<float> Scale, CardSpeed;

    public override void Load()
    {
        Logger = Log;
        Folder = System.IO.Path.GetDirectoryName(typeof(Plugin).Assembly.Location);
        On = Config.Bind("General", "On", true, "The FM27 Smooth switch of the game's graphics settings.");
        Scale = Config.Bind("General", "RenderScale", 0f, "3D resolution while it is on, 0.4 to 1. 0: chosen for this graphics card and screen.");
        CardSpeed = Config.Bind("General", "CardSpeed", 1f, "Speed of the graphics card, 1 being a Radeon 780M. Written by Install.");
        AddComponent<Driver>();
    }
}

/// <summary>Runs everything from Unity's own update, never from inside the game's code.</summary>
public sealed class Driver : MonoBehaviour
{
    private const int MaxErrors = 5;
    private float _nextButton, _nextLook;
    private int _errors;

    public Driver(IntPtr p) : base(p) { }

    private void Update()
    {
        float now = Time.unscaledTime;
        if (now >= _nextButton) { _nextButton = now + 0.5f; Try(Button.Refresh); }
        if (now >= _nextLook) { _nextLook = now + 1f; Try(Look.Refresh); }
    }

    /// <summary>After a few errors the mod gives the original look back and stops.</summary>
    private void Try(Action action)
    {
        try { action(); }
        catch (Exception e)
        {
            Plugin.Logger.LogError(e);
            if (++_errors < MaxErrors) return;
            Plugin.Logger.LogError("Too many errors: FM27 Smooth is now off until the game is restarted.");
            try { Look.Restore(); } catch (Exception again) { Plugin.Logger.LogError(again); }
            enabled = false;
        }
    }

    private void OnApplicationQuit() { Try(Look.Restore); Direct.Remove(); }
}
