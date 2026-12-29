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
    private static float _next, _calm;
    private static bool _used;

    internal static void Use()
    {
        float now = Time.unscaledTime;
        if (!_used) { _used = true; _calm = now + 10; _next = 0; }
        if (now < _next) return;
        _next = now + (now < _calm ? 1 : 10);

        var lights = GameObject.Find("MatchPlaybackController/MatchComponents/Stadium/MatchLights");
        if (lights != null)
            for (int i = 0; i < lights.transform.childCount; i++) Floodlight(lights.transform.GetChild(i).gameObject);
        if (Seen.Add(0)) Ground();

        for (int s = 0; s < SceneManager.sceneCount; s++)
        {
            var scene = SceneManager.GetSceneAt(s);
            if (!scene.isLoaded) continue;
            foreach (var root in scene.GetRootGameObjects())
                if (root.name.StartsWith("Player_") || root.name.StartsWith("Manager(")) Person(root);
        }
    }

    internal static void Restore()
    {
        _used = false;
        foreach (var undo in Undo) undo();
        Undo.Clear();
        Seen.Clear();
    }

    private static void Floodlight(GameObject o)
    {
        var light = o.GetComponent<Light>();
        var data = o.GetComponent<UniversalAdditionalLightData>();
        if (light == null || data == null || !Seen.Add(light.GetInstanceID())) return;
        var shadows = light.shadows;
        if (!o.name.EndsWith("(Fill)")) // the main light of each corner
        {
            light.shadows = LightShadows.None;
            Undo.Add(() => { if (light != null) light.shadows = shadows; });
            return;
        }
        int layers = light.renderingLayerMask, tier = data.m_AdditionalLightsShadowResolutionTier;
        light.shadows = LightShadows.Soft;
        light.renderingLayerMask = OnPitch;
        data.m_CustomShadowLayers = true;
        data.m_AdditionalLightsShadowResolutionTier = 0;
        Undo.Add(() =>
        {
            if (light == null || data == null) return;
            light.shadows = shadows;
            light.renderingLayerMask = layers;
            data.m_CustomShadowLayers = false;
            data.m_AdditionalLightsShadowResolutionTier = tier;
        });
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
