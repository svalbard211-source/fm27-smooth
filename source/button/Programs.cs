using System.Collections.Generic;
using System.IO;
using Il2CppInterop.Runtime;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace FM27Smooth;

/// <summary>
/// Lighter copies of the game's drawing programs (shaders), made from the player's own game files and kept in
/// files of our own. While it is on, the materials use the copies; the originals stay loaded, untouched.
/// </summary>
internal static class Programs
{
    private const string LastStep = "Hidden/Universal Render Pipeline/FinalPost", ColourStep = "Hidden/Universal Render Pipeline/UberPost";
    private static readonly Dictionary<string, Shader> Light = new(), Originals = new();
    private static bool _loaded, _used;
    private static float _next, _calm;

    internal static bool HasLastSteps => Light.ContainsKey(LastStep) && Light.ContainsKey(ColourStep);

    internal static void Load(string folder)
    {
        if (_loaded) return;
        _loaded = true;
        if (!Directory.Exists(folder)) return;
        foreach (var file in Directory.GetFiles(folder, "*.bundle"))
        {
            if (!Made.ForThisGame(Path.GetFileName(file))) continue;
            var bundle = AssetBundle.LoadFromFileAsync(file).assetBundle; // the only form left in the game
            if (bundle == null) { Plugin.Logger.LogInfo("Not loaded: " + Path.GetFileName(file)); continue; }
            foreach (var asset in bundle.LoadAllAssetsAsync(Il2CppType.Of<Shader>()).allAssets)
            {
                var shader = asset.TryCast<Shader>();
                if (shader == null) continue;
                shader.hideFlags = HideFlags.HideAndDontSave;
                Light[shader.name] = shader;
            }
            bundle.Unload(false);
        }
        Plugin.Logger.LogInfo(Light.Count + " light programs");
    }

    /// <summary>Often at first, then now and then: players and objects also arrive during a match.</summary>
    internal static void Use()
    {
        float now = Time.unscaledTime;
        if (!_used) { _calm = now + 10; _next = 0; }
        if (now < _next) return;
        _next = now + (now < _calm ? 1 : 30);
        _used = true;
        Swap(true);
    }

    /// <summary>The game has just changed its settings: look often again for a while.</summary>
    internal static void Again() { _calm = Time.unscaledTime + 10; _next = 0; }

    internal static void Restore()
    {
        if (!_used) return;
        _used = false;
        Swap(false);
    }

    private static void Swap(bool light)
    {
        int count = 0;
        foreach (var o in Resources.FindObjectsOfTypeAll(Il2CppType.Of<Material>()))
        {
            var material = o.Cast<Material>();
            var shader = material.shader;
            if (shader == null || !Light.TryGetValue(shader.name, out var ours)) continue;
            bool isOurs = shader.Pointer == ours.Pointer;
            if (isOurs == light) continue;
            if (light) Keep(shader);
            else if ((ours = Original(shader.name, ours)) == null) continue;
            int queue = material.renderQueue;
            var keywords = material.shaderKeywords;
            material.shader = ours;
            material.shaderKeywords = keywords;
            material.renderQueue = queue;
            count++;
        }
        if (!light)
        {
            foreach (var shader in Originals.Values)
                if (shader != null) shader.hideFlags &= ~HideFlags.DontUnloadUnusedAsset;
            Originals.Clear();
        }
        if (count > 0) Plugin.Logger.LogInfo(count + (light ? " materials lightened" : " materials restored"));
    }

    /// <summary>No material uses it any more: without this the game would unload it. Each match may bring a new one.</summary>
    private static void Keep(Shader shader)
    {
        if (Originals.TryGetValue(shader.name, out var known) && known != null && known.Pointer == shader.Pointer) return;
        if (known != null) known.hideFlags &= ~HideFlags.DontUnloadUnusedAsset;
        shader.hideFlags |= HideFlags.DontUnloadUnusedAsset;
        Originals[shader.name] = shader;
    }

    /// <summary>The game's own program, or null when it is gone: a missing one would paint everything pink.</summary>
    private static Shader Original(string name, Shader ours)
    {
        if (Originals.TryGetValue(name, out var known) && known != null) return known;
        foreach (var o in Resources.FindObjectsOfTypeAll(Il2CppType.Of<Shader>()))
        {
            var shader = o.Cast<Shader>();
            if (shader.Pointer != ours.Pointer && shader.name == name) return Originals[name] = shader;
        }
        return null;
    }

    /// <summary>The last two steps of the image belong to the renderer, not to a material.</summary>
    internal static void SetLastSteps(PostProcessData data)
    {
        data.shaders.finalPostPassPS = Light[LastStep];
        data.shaders.uberPostPS = Light[ColourStep];
    }
}
