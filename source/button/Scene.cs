using System.Collections.Generic;
using Il2CppInterop.Runtime;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace FM27Smooth;

/// <summary>
/// The floodlights draw the shadows of the players, the goals and the ball, and no longer those of the whole
/// stadium. Everything changed here is written down first, and put back when it is switched off.
/// </summary>
internal static class Scene
{
    private const int OnPitch = 128; // drawing layer that the goals and the ball already have
    private static readonly List<System.Action> Undo = new();
    private static readonly HashSet<int> Seen = new();
    private const float Faint = 3000; // half of what they give at night
    private static float _next, _calm;
    private static bool _used;

    internal static void Use()
    {
        float now = Time.unscaledTime;
        if (!_used) { _used = true; _calm = now + 10; _next = 0; }
        Floodlights();
        if (now < _next) return;
        bool calm = now >= _calm;
        _next = now + (calm ? 30 : 1);
        if (Seen.Add(calm ? -1 : -2)) Sun.Shadows(); // at once, then when the stadium is complete

        if (Seen.Add(0)) Ground();

        for (int s = 0; s < SceneManager.sceneCount; s++)
        {
            var scene = SceneManager.GetSceneAt(s);
            if (!scene.isLoaded) continue;
            foreach (var root in scene.GetRootGameObjects())
                if (root.name.StartsWith("Player_") || root.name.StartsWith("Manager(")) Person(root);
        }
    }

    /// <summary>The game has just changed its settings: look often again for a while.</summary>
    internal static void Again() { Seen.Remove(-1); _calm = Time.unscaledTime + 10; _next = 0; }

    internal static void Restore()
    {
        _used = false;
        GiveBackFloodlights();
        foreach (var undo in Undo) undo();
        Undo.Clear();
        Seen.Clear();
    }

    private sealed class Lamp
    {
        internal Light Light;
        internal UniversalAdditionalLightData Data;
        internal bool Main; // the main light of each corner, as opposed to its "(Fill)"
        internal LightShadows Shadows;
        internal LightShadows? Given;
        internal int Layers, Tier;
    }

    private static readonly List<Lamp> Lamps = new();

    /// <summary>The game sets its floodlights again when the Graphics Quality changes: checked every time.</summary>
    private static void Floodlights()
    {
        if (Lamps.Count > 0 && Lamps[0].Light == null) Lamps.Clear(); // another stadium
        if (Lamps.Count == 0)
        {
            var lights = GameObject.Find("MatchPlaybackController/MatchComponents/Stadium/MatchLights");
            if (lights == null) return;
            for (int i = 0; i < lights.transform.childCount; i++)
            {
                var o = lights.transform.GetChild(i).gameObject;
                var light = o.GetComponent<Light>();
                var data = o.GetComponent<UniversalAdditionalLightData>();
                if (light == null || data == null) continue;
                Lamps.Add(new Lamp { Light = light, Data = data, Main = !o.name.EndsWith("(Fill)"), Shadows = light.shadows,
                    Layers = light.renderingLayerMask, Tier = data.m_AdditionalLightsShadowResolutionTier });
            }
        }
        foreach (var lamp in Lamps)
        {
            if (lamp.Light == null) continue;
            // By day the floodlights are too faint for their shadows to be seen.
            var wanted = lamp.Main || lamp.Light.intensity < Faint ? LightShadows.None : LightShadows.Soft;
            if (lamp.Light.shadows != wanted)
            {
                if (lamp.Light.shadows != lamp.Given) lamp.Shadows = lamp.Light.shadows;
                lamp.Light.shadows = wanted;
            }
            lamp.Given = wanted;
            if (lamp.Main) continue;
            lamp.Light.renderingLayerMask = OnPitch;
            lamp.Data.m_CustomShadowLayers = true;
            lamp.Data.m_AdditionalLightsShadowResolutionTier = 0;
        }
    }

    private static void GiveBackFloodlights()
    {
        foreach (var lamp in Lamps)
        {
            if (lamp.Light == null) continue;
            lamp.Light.shadows = lamp.Shadows;
            if (lamp.Main) continue;
            lamp.Light.renderingLayerMask = lamp.Layers;
            lamp.Data.m_CustomShadowLayers = false;
            lamp.Data.m_AdditionalLightsShadowResolutionTier = lamp.Tier;
        }
        Lamps.Clear();
    }

    /// <summary>Drawn after the pitch and the stands, the hidden part of the ground costs nothing.</summary>
    private static void Ground()
    {
        foreach (var o in Resources.FindObjectsOfTypeAll(Il2CppType.Of<Material>()))
        {
            var material = o.Cast<Material>();
            if (!material.name.StartsWith("GrassWild_01_M")) continue;
            int queue = material.renderQueue;
            if (queue >= 2100) continue;
            material.renderQueue = 2100;
            Undo.Add(() => { if (material != null) material.renderQueue = queue; });
        }
    }

    private static void Person(GameObject root)
    {
        foreach (var part in root.GetComponentsInChildren(Il2CppType.Of<Renderer>(), true))
        {
            var renderer = part.Cast<Renderer>();
            if (renderer.shadowCastingMode == ShadowCastingMode.Off || !Seen.Add(renderer.GetInstanceID())) continue;
            uint layers = renderer.renderingLayerMask;
            if ((layers & OnPitch) != 0) continue;
            renderer.renderingLayerMask = layers | OnPitch;
            Undo.Add(() => { if (renderer != null) renderer.renderingLayerMask = layers; });
        }
    }
}
