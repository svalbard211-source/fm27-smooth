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
    // The element that holds Graphics Quality on each page: all the preferences, and the short version.
    private static readonly string[] Anchors = { "GraphicsQuality", "GraphicsQualitySection" };
    private static readonly List<Action> Lines = new();
    private static readonly Color OnColor = new(0.18f, 0.80f, 0.55f), OffColor = new(0.35f, 0.37f, 0.42f);

    internal static void Refresh()
    {
        foreach (var document in Object.FindObjectsByType<UIDocument>(FindObjectsSortMode.None))
        {
            var root = document.rootVisualElement;
            if (root == null) continue;
            foreach (var name in Anchors)
            {
                var anchor = root.Q(name, (string)null);
                // The short page also has a title called GraphicsQuality, inside its own section.
                if (anchor?.parent == null || anchor.parent.name == Anchors[1]) continue;
                if (anchor.parent.Q(Name, (string)null) == null) Add(anchor);
            }
        }
    }

    private static void Add(VisualElement anchor)
    {
        var line = new VisualElement { name = Name };
        line.style.flexDirection = FlexDirection.Row;
        line.style.justifyContent = Justify.SpaceBetween;
        line.style.alignItems = Align.Center;
        line.style.marginBottom = 12;
        var title = new Label("FM27 Smooth");
        title.AddToClassList("heading-xsmall-14px");
        title.AddToClassList("global-text-primary");
        var track = new VisualElement();
        track.style.width = 40; track.style.height = 22; track.style.paddingLeft = 3; track.style.paddingRight = 3;
        track.style.flexDirection = FlexDirection.Row; track.style.alignItems = Align.Center;
        Round(track, 11);
        var knob = new VisualElement { pickingMode = PickingMode.Ignore };
        knob.style.width = 16; knob.style.height = 16;
        knob.style.backgroundColor = Color.white;
        Round(knob, 8);
        track.Add(knob); line.Add(title); line.Add(track);
        void Draw()
        {
            track.style.backgroundColor = Plugin.On.Value ? OnColor : OffColor;
            track.style.justifyContent = Plugin.On.Value ? Justify.FlexEnd : Justify.FlexStart;
        }
        Lines.Add(Draw);
        line.RegisterCallback<ClickEvent>((Action<ClickEvent>)(_ =>
        {
            Plugin.On.Value = !Plugin.On.Value;
            foreach (var draw in Lines) draw();
            Look.Refresh();
        }));
        Draw();
        anchor.parent.Insert(anchor.parent.IndexOf(anchor), line);
        Plugin.Logger.LogInfo("Switch added next to " + anchor.name);
    }

    private static void Round(VisualElement e, float r)
    {
        e.style.borderTopLeftRadius = r; e.style.borderTopRightRadius = r;
        e.style.borderBottomLeftRadius = r; e.style.borderBottomRightRadius = r;
    }
}
