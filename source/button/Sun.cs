using System.Collections.Generic;
using Il2CppInterop.Runtime;
using UnityEngine;
using UnityEngine.Rendering;
using Umbra;
using Object = UnityEngine.Object;

namespace FM27Smooth;

/// <summary>
/// In the sun, only what is big enough to see its shadow draws one: the stands and the people, not the city
/// outside nor each seat. The game also darkens the shade in a step over the whole image; the same contrast
/// is had here with a stronger sun, as the exposure follows.
/// </summary>
internal static class Sun
{
    private const string Match = "MatchPlaybackController/MatchComponents/";
    private const float Big = 5; // metres
    private static Light _light;
    private static UmbraSoftShadows _soft;
    private static float _own, _ours;
    private static readonly List<(Renderer, ShadowCastingMode)> Small = new();
    private static readonly List<LODGroup> City = new();

    /// <summary>Whether the sun draws shadows in this match.</summary>
    internal static bool Shines => _light != null && _light.isActiveAndEnabled && _light.shadows != LightShadows.None && _light.intensity > 0;

    internal static void Find()
    {
        Reflect();
        if (_light != null) return;
        _ours = 0;
        var sun = GameObject.Find(Match + "TimeOfDay/Sun");
        if (sun == null) return;
        _light = sun.GetComponent<Light>();
        _soft = sun.GetComponent<UmbraSoftShadows>();
    }

    private static ReflectionProbe _sky;
    private static DefaultReflectionMode _mode;
    private static Texture _texture;
    private static bool _used;

    /// <summary>
    /// The game mixes several reflections of the stadium for each point of the image. The largest one, given as
    /// the reflection of the whole match, costs nothing and looks the same from the stands.
    /// </summary>
    private static void Reflect()
    {
        if (_sky == null)
            foreach (var probe in Object.FindObjectsByType<ReflectionProbe>(FindObjectsSortMode.None))
            {
                if (probe.transform.parent == null || probe.transform.parent.name != "ActiveProbes" || probe.texture == null) continue;
                if (_sky == null || probe.texture.width > _sky.texture.width) _sky = probe;
            }
        var texture = _sky == null ? null : _sky.texture;
        if (texture == null || (_used && RenderSettings.customReflectionTexture == texture)) return;
        if (!_used) { _used = true; _mode = RenderSettings.defaultReflectionMode; _texture = RenderSettings.customReflectionTexture; }
        RenderSettings.customReflectionTexture = texture;
        RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
    }

    private static void GiveBackReflection()
    {
        if (_used)
        {
            RenderSettings.defaultReflectionMode = _mode;
            RenderSettings.customReflectionTexture = _texture;
        }
        _used = false; _texture = null; _sky = null;
    }

    /// <summary>The time of day moves on during a match: checked for each frame.</summary>
    internal static void Update()
    {
        if (_light == null || _light.intensity == _ours) return;
        _own = _light.intensity;
        float shade = 1;
        if (Look.SoftSun && Shines && _soft != null && _soft.isActiveAndEnabled && _soft.profile != null && _soft.profile.overlayShadows)
            shade = 1 - Mathf.Clamp(_soft.profile.overlayShadowsIntensity, 0, 0.8f);
        _light.intensity = _own * (1 + (1 / shade - 1) * Stronger);
        _ours = _light.intensity;
    }

    internal static float Stronger = 1.25f; // the light of the sky, which the sun must make up for too

    internal static void Shadows()
    {
        GiveBackShadows();
        var city = GameObject.Find(Match + "CityGeneratorComponent");
        Lighten(city, float.MaxValue);
        // The city, seen from far away between two stands, in its simplest shapes.
        if (city != null)
            foreach (var part in city.GetComponentsInChildren(Il2CppType.Of<LODGroup>(), true))
            {
                var group = part.Cast<LODGroup>();
                group.ForceLOD(group.lodCount - 1);
                City.Add(group);
            }
        Lighten(GameObject.Find(Match + "Stadium/StadiumGenerator"), Big);
    }

    private static void Lighten(GameObject root, float big)
    {
        if (root == null) return;
        foreach (var part in root.GetComponentsInChildren(Il2CppType.Of<Renderer>(), true))
        {
            var renderer = part.Cast<Renderer>();
            var mode = renderer.shadowCastingMode;
            if (mode is ShadowCastingMode.Off or ShadowCastingMode.ShadowsOnly || renderer.bounds.size.magnitude > big) continue;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            Small.Add((renderer, mode));
        }
    }

    private static void GiveBackShadows()
    {
        foreach (var (renderer, mode) in Small) if (renderer != null) renderer.shadowCastingMode = mode;
        Small.Clear();
        foreach (var group in City) if (group != null) group.ForceLOD(-1);
        City.Clear();
    }

    /// <summary>Another Graphics Quality may not darken the shade: worked out again.</summary>
    internal static void Again()
    {
        if (_light != null && _ours > 0 && _light.intensity == _ours) _light.intensity = _own;
        _ours = 0;
    }

    internal static void Restore()
    {
        GiveBackShadows();
        GiveBackReflection();
        Again();
        _light = null; _soft = null;
    }
}
