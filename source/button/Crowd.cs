using System.Collections.Generic;
using System.IO;
using FM.Graphics.Crowd;
using Il2CppInterop.Runtime;
using UnityEngine;
using Object = UnityEngine.Object;

namespace FM27Smooth;

/// <summary>
/// The full crowd, with simpler models for spectators far from the camera. They come from a copy, made from the
/// player's own files. While it is on, the crowd's drawing list points to them; then it gets its own back.
/// </summary>
internal static class Crowd
{
    private static AssetBundle _bundle;
    private static readonly Dictionary<string, string> Address = new();
    private static readonly Dictionary<string, Mesh> Light = new(), Originals = new();
    private static CrowdController _crowd;
    private static bool _loaded;
    private static float _next;

    internal static void Use(bool force = false)
    {
        if (!force && Time.unscaledTime < _next) return;
        _next = Time.unscaledTime + 1;
        Swap(true);
    }

    internal static void Restore()
    {
        if (_crowd != null) Swap(false);
        _crowd = null;
        Originals.Clear();
    }

    internal static void Unload()
    {
        if (_bundle != null) _bundle.Unload(false);
        _bundle = null;
    }

    private static System.IntPtr _seen;
    private static float _since, _busy;

    /// <summary>The game builds its crowd over several seconds, also after a change of quality. Never step in.</summary>
    private static bool Settled()
    {
        float now = Time.unscaledTime;
        var list = _crowd.m_isBuilding ? null : _crowd.m_crowdBuffers?.PeopleMeshes;
        var state = list == null || list.Count == 0 || list[0] == null ? System.IntPtr.Zero : list[0].Pointer;
        if (state != _seen) { _seen = state; _since = now; }
        return state != System.IntPtr.Zero && now - _since > 1.5f && now > _busy;
    }

    private static void Swap(bool light)
    {
        if (_crowd == null)
        {
            Originals.Clear();
            var found = Object.FindFirstObjectByType(Il2CppType.Of<CrowdController>());
            _crowd = found == null ? null : found.Cast<CrowdController>();
            if (_crowd == null) return;
        }
        if (light && !Settled()) return;
        if (_crowd.m_isBuilding || _crowd.m_crowdBuffers == null || _crowd.m_crowdRender == null) return;
        var render = _crowd.m_crowdRender.TryCast<CrowdRenderIndirect>();
        if (render == null || render.m_renderArgumentsGraphicsBuffer == null) return;
        var buffers = _crowd.m_crowdBuffers;
        int count = 0;
        foreach (var list in new[] { buffers.PeopleMeshes, buffers.PropMeshes })
            for (int i = 0; list != null && i < list.Count; i++)
            {
                var other = Other(list[i], light);
                if (other == null) continue;
                list[i] = other;
                count++;
            }
        for (int i = 0; buffers.SeatMeshes != null && i < buffers.SeatMeshes.Length; i++)
        {
            var other = Other(buffers.SeatMeshes[i], light);
            if (other == null) continue;
            buffers.SeatMeshes[i] = other;
            count++;
        }
        if (count == 0) return;
        // The drawing list holds the number of triangles of each model. The game writes it again itself: it
        // first waits for the graphics chip to be done with the old one.
        if (_crowd.isActiveAndEnabled) _crowd.StartCoroutine(render.RebuildAsync());
        _busy = Time.unscaledTime + 2;
        Plugin.Logger.LogInfo(count + (light ? " crowd models lightened" : " crowd models restored"));
    }

    private static Mesh Other(Mesh mesh, bool light)
    {
        if (mesh == null) return null;
        var name = mesh.name;
        if (!light) return Light.TryGetValue(name, out var ours) && ours != null && ours.Pointer == mesh.Pointer
            && Originals.TryGetValue(name, out var original) && original != null ? original : null;
        var model = Load(name);
        if (model == null || model.Pointer == mesh.Pointer) return null;
        Originals[name] = mesh;
        return model;
    }

    private static Mesh Load(string name)
    {
        if (!_loaded)
        {
            _loaded = true;
            var list = Path.Combine(Plugin.Folder, "crowd.txt");
            if (!File.Exists(list) || !Made.ForThisGame("crowd.models")) return null;
            foreach (var line in File.ReadAllLines(list))
            {
                var part = line.Split('\t');
                if (part.Length == 2) Address[part[0]] = part[1];
            }
            _bundle = AssetBundle.LoadFromFileAsync(Path.Combine(Plugin.Folder, "crowd.models")).assetBundle;
        }
        if (Light.TryGetValue(name, out var mesh)) return mesh;
        if (_bundle == null || !Address.TryGetValue(name, out var address)) return null;
        var asset = _bundle.LoadAssetAsync(address, Il2CppType.Of<Mesh>()).asset;
        mesh = asset == null ? null : asset.TryCast<Mesh>();
        if (mesh != null) mesh.hideFlags = HideFlags.HideAndDontSave;
        return Light[name] = mesh;
    }
}
