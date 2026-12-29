using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;
using Object = UnityEngine.Object;

namespace FM27Smooth;

/// <summary>Adds the FM27 Smooth line just above Graphics Quality, on both settings pages of the game.</summary>
internal static class Button
{
    private const string Name = "FM27Smooth";
    private static readonly List<Action> Lines = new();
    private static readonly Color OnColor = new(0.306f, 0.922f, 0.239f);

    /// <summary>The three places where FM shows Graphics Quality.</summary>
    internal static void Refresh()
    {
        foreach (var document in Object.FindObjectsByType<UIDocument>(FindObjectsSortMode.None))
        {
            var root = document.name == "MainUIDocument" ? document.rootVisualElement : null;
            if (root == null) continue;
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
    }

    private static void Add(VisualElement parent, VisualElement before, float space, bool described)
    {
        if (parent.Q(Name, (string)null) != null) return;
        var line = new VisualElement { name = Name };
        line.style.flexDirection = FlexDirection.Row;
        line.style.justifyContent = Justify.SpaceBetween;
        line.style.alignSelf = Align.Stretch;
        line.style.alignItems = Align.Center;
        line.style.marginBottom = space;
        line.style.flexShrink = 0;
        var texts = new VisualElement();
        var title = new Label("FM27 Smooth");
        title.AddToClassList("heading-xsmall-14px");
        title.AddToClassList("global-text-primary");
        texts.Add(title);
        if (described)
        {
            var words = new Label(Made.Outdated
                ? "The game was updated: close it and open Install again."
                : "Makes 3D matches smoother, at any Graphics Quality.");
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
        void Draw()
        {
            state.text = Plugin.On.Value ? "On" : "Off";
            var color = Plugin.On.Value ? OnColor : Color.white;
            knob.style.backgroundColor = color;
            track.style.borderTopColor = track.style.borderBottomColor = color;
            track.style.borderLeftColor = track.style.borderRightColor = color;
            track.style.justifyContent = Plugin.On.Value ? Justify.FlexEnd : Justify.FlexStart;
        }
        Lines.Add(Draw);
        // The game keeps the end of a click for itself: only the press reaches this line.
        line.RegisterCallback<PointerDownEvent>((Action<PointerDownEvent>)(_ =>
        {
            Plugin.On.Value = !Plugin.On.Value;
            foreach (var draw in Lines) draw();
            Look.Refresh();
        }));
        Draw();
        parent.Insert(parent.IndexOf(before), line);
        Plugin.Logger.LogInfo("Switch added next to " + before.name);
    }

    private static void Round(VisualElement e, float r)
    {
        e.style.borderTopLeftRadius = r; e.style.borderTopRightRadius = r;
        e.style.borderBottomLeftRadius = r; e.style.borderBottomRightRadius = r;
    }
}
