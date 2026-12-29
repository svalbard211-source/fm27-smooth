using System;
using System.Collections.Generic;
using BepInEx.Configuration;
using UnityEngine;
using UnityEngine.UIElements;
using Object = UnityEngine.Object;

namespace FM27Smooth;

/// <summary>Adds the FM27 Smooth lines just above Graphics Quality, on both settings pages of the game.</summary>
internal static class Button
{
    private const string Name = "FM27Smooth", Second = "FM27SmoothSharper", Third = "FM27SmoothFps";
    private static bool _listening;
    private static float _clicked;
    private static readonly List<Func<bool>> Lines = new();
    private static readonly Color OnColor = new(0.306f, 0.922f, 0.239f);

    /// <summary>The three places where FM shows Graphics Quality.</summary>
    internal static void Refresh()
    {
        // Looking through the whole interface takes 1 to 2 ms: during a match, only after a click.
        float now = Time.unscaledTime;
        if (_listening && Look.InMatch && now > _clicked + 3) return;
        foreach (var document in Object.FindObjectsByType<UIDocument>(FindObjectsSortMode.None))
        {
            var root = document.name == "MainUIDocument" ? document.rootVisualElement : null;
            if (root == null) continue;
            Counter.Root = root;
            if (!_listening)
            {
                _listening = true;
                root.RegisterCallback<PointerDownEvent>((Action<PointerDownEvent>)(_ => _clicked = Time.unscaledTime), TrickleDown.TrickleDown);
            }
            // Preferences, Quick
            var quick = root.Q("GraphicsQualitySection", (string)null);
            if (quick?.parent != null) Add(quick.parent, quick, 12, false);
            // Preferences, Detailed
            var detailed = root.Q("3DPreferencesBlock", (string)null)?.Q("GraphicsQuality", (string)null);
            if (detailed?.parent != null) Add(detailed.parent, detailed, 14, true);
            // Settings of a match
            var match = root.Q("graphics-quality-frame", (string)null);
            if (match != null && match.hierarchy.childCount > 0) Add(match, match.hierarchy[0], 12, false);
        }
        Draw();
    }

    /// <summary>The interface is built again at times: lines that are gone are forgotten.</summary>
    private static void Draw() => Lines.RemoveAll(draw => !draw());

    private static void Add(VisualElement parent, VisualElement before, float space, bool described)
    {
        if (parent.Q(Name, (string)null) != null) return;
        Line(parent, before, 4, Name, "FM27 Smooth", !described ? null : Made.Outdated
            ? "The game was updated: close it and open Install again."
            : "Makes 3D matches smoother, at any Graphics Quality.", Plugin.On, () => true);
        Line(parent, before, 4, Second, "Sharper Image", !described ? null
            : "More detail, about a quarter fewer frames per second.", Plugin.Sharper,
            () => Plugin.On.Value && ImageSize.CanBeSharper(Look.Level));
        Line(parent, before, space, Third, "FPS Counter", !described ? null
            : "Shows the frames per second in a corner of the screen.", Plugin.Counter, () => true);
        Plugin.Logger.LogInfo("Switches added next to " + before.name);
    }

    private static void Line(VisualElement parent, VisualElement before, float space, string name, string text,
        string description, ConfigEntry<bool> value, Func<bool> shown)
    {
        var line = new VisualElement { name = name };
        line.style.flexDirection = FlexDirection.Row;
        line.style.justifyContent = Justify.SpaceBetween;
        line.style.alignSelf = Align.Stretch;
        line.style.alignItems = Align.Center;
        line.style.marginBottom = space;
        line.style.flexShrink = 0;
        var texts = new VisualElement();
        var title = new Label(text);
        title.AddToClassList("heading-xsmall-14px");
        title.AddToClassList("global-text-primary");
        // The Quick page has little room left: no space around the words.
        title.style.marginTop = title.style.marginBottom = title.style.paddingTop = title.style.paddingBottom = 0;
        texts.Add(title);
        if (description != null)
        {
            var words = new Label(description);
            words.AddToClassList("body-regular-12px");
            words.AddToClassList("global-text-secondary");
            words.style.fontSize = 12;
            words.style.marginTop = 4;
            texts.Add(words);
        }
        var right = new VisualElement();
        right.style.flexDirection = FlexDirection.Row;
        right.style.alignItems = Align.Center;
        var state = new Label();
        state.AddToClassList("global-text-primary");
        state.style.fontSize = 12;
        state.style.marginRight = 4;
        state.style.marginTop = state.style.marginBottom = state.style.paddingTop = state.style.paddingBottom = 0;
        // Same shape and colours as the game's own switches.
        var track = new VisualElement();
        track.style.width = 32; track.style.height = 16; track.style.paddingLeft = 3; track.style.paddingRight = 3;
        track.style.flexDirection = FlexDirection.Row; track.style.alignItems = Align.Center;
        track.style.backgroundColor = new Color(1, 1, 1, 0.08f);
        track.style.marginRight = 4;
        track.style.borderTopWidth = track.style.borderBottomWidth = track.style.borderLeftWidth = track.style.borderRightWidth = 1.3f;
        Round(track, 8);
        var knob = new VisualElement { pickingMode = PickingMode.Ignore };
        knob.style.width = 10; knob.style.height = 10;
        Round(knob, 5);
        track.Add(knob); right.Add(state); right.Add(track); line.Add(texts); line.Add(right);
        bool drawn = false, last = false, visible = true;
        bool Update()
        {
            if (drawn && line.panel == null) return false;
            bool now = value.Value, wanted = shown();
            if (wanted != visible) line.style.display = (visible = wanted) ? DisplayStyle.Flex : DisplayStyle.None;
            if (drawn && now == last) return true;
            drawn = true;
            last = now;
            state.text = now ? "On" : "Off";
            var color = now ? OnColor : Color.white;
            knob.style.backgroundColor = color;
            track.style.borderTopColor = track.style.borderBottomColor = color;
            track.style.borderLeftColor = track.style.borderRightColor = color;
            track.style.justifyContent = now ? Justify.FlexEnd : Justify.FlexStart;
            return true;
        }
        Lines.Add(Update);
        // The game keeps the end of a click for itself: only the press reaches this line.
        line.RegisterCallback<PointerDownEvent>((Action<PointerDownEvent>)(_ =>
        {
            value.Value = !value.Value;
            Draw();
            Look.Refresh();
        }));
        Update();
        parent.Insert(parent.IndexOf(before), line);
    }

    private static void Round(VisualElement e, float r)
    {
        e.style.borderTopLeftRadius = r; e.style.borderTopRightRadius = r;
        e.style.borderBottomLeftRadius = r; e.style.borderBottomRightRadius = r;
    }
}
