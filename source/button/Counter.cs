using UnityEngine;
using UnityEngine.UIElements;

namespace FM27Smooth;

/// <summary>The frames per second, in the bottom left corner of the game, for as long as its switch is on.</summary>
internal static class Counter
{
    private const float Seconds = 0.5f;
    private static Label _label;
    private static int _frames;
    private static float _since;

    /// <summary>The interface of the game, once found.</summary>
    internal static VisualElement Root;

    /// <summary>Called for each frame, with FM27 Smooth on or off.</summary>
    internal static void Frame()
    {
        _frames++;
        float time = Time.unscaledTime - _since;
        if (time < Seconds) return;
        int rate = Mathf.RoundToInt(_frames / time);
        _frames = 0;
        _since = Time.unscaledTime;
        if (Root == null) return;
        if (!Plugin.Counter.Value)
        {
            _label?.RemoveFromHierarchy();
            _label = null;
            return;
        }
        _label ??= Create();
        // Last in the interface, so that it stays above the pages of the game.
        if (_label.parent == null || Root.hierarchy.IndexOf(_label) != Root.hierarchy.childCount - 1) Root.hierarchy.Add(_label);
        _label.text = rate + " FPS";
    }

    private static Label Create()
    {
        var label = new Label { name = "FM27SmoothCounter", pickingMode = PickingMode.Ignore };
        label.AddToClassList("heading-xsmall-14px");
        var style = label.style;
        style.position = Position.Absolute;
        style.left = 12; style.bottom = 12;
        style.paddingLeft = style.paddingRight = 8;
        style.paddingTop = style.paddingBottom = 4;
        style.color = Color.white;
        style.backgroundColor = new Color(0, 0, 0, 0.65f);
        return label;
    }
}
