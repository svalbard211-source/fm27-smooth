using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace FM27Smooth;

/// <summary>
/// The lighter look. The game's own render settings are never edited: a copy is changed and used in their
/// place while the switch is on. Nothing is written to the game's files.
/// </summary>
internal static class Look
{
    // Effects that cost more than they show, by the name of their class.
    private static readonly HashSet<string> Effects = new()
    {
        "ShinySSRR", "RadiantShadowMapRenderFeature", "RadiantRenderFeature", "UmbraRenderFeature", "Beautify",
        "RoughnessDebugRenderFeature",
    };

    private static UniversalRenderPipelineAsset _original, _copy;
    private static float _lodBias, _meshLod;

    internal static void Refresh()
    {
        if (!Plugin.On.Value) { Restore(); return; }
        var current = QualitySettings.renderPipeline?.TryCast<UniversalRenderPipelineAsset>();
        if (current == null) return;
        if (_copy == null || current.Pointer != _copy.Pointer)
        {
            // First time, or the player chose another Graphics Quality.
            if (_original != null) Forget();
            _original = current;
            _copy = Copy(current);
            _lodBias = QualitySettings.lodBias;
            _meshLod = QualitySettings.meshLodThreshold;
            QualitySettings.renderPipeline = _copy;
            Plugin.Logger.LogInfo("On, over " + current.name);
        }
        Lighten(_copy);
        QualitySettings.lodBias = Mathf.Min(_lodBias, 1f);
        QualitySettings.meshLodThreshold = 100f; // simpler stewards and photographers
    }

    internal static void Restore()
    {
        if (_original == null) return;
        var current = QualitySettings.renderPipeline;
        if (current != null && _copy != null && current.Pointer == _copy.Pointer)
        {
            QualitySettings.renderPipeline = _original;
            QualitySettings.lodBias = _lodBias;
            QualitySettings.meshLodThreshold = _meshLod;
        }
        Plugin.Logger.LogInfo("Off, back to " + _original.name);
        Forget();
    }

    private static void Forget()
    {
        if (_copy != null) Object.Destroy(_copy);
        _copy = _original = null;
    }

    private static UniversalRenderPipelineAsset Copy(UniversalRenderPipelineAsset source)
    {
        var copy = Object.Instantiate(source);
        copy.name = source.name + " (FM27 Smooth)";
        copy.hideFlags = HideFlags.HideAndDontSave;
        for (int i = 0; i < copy.m_RendererDataList.Length; i++)
        {
            if (copy.m_RendererDataList[i] == null) continue;
            var data = Object.Instantiate(copy.m_RendererDataList[i]);
            data.hideFlags = HideFlags.HideAndDontSave;
            var features = data.m_RendererFeatures;
            for (int k = features.Count - 1; k >= 0; k--)
                if (features[k] != null && Effects.Contains(features[k].GetIl2CppType().Name)) features.RemoveAt(k);
            copy.m_RendererDataList[i] = data;
        }
        return copy;
    }

    /// <summary>Repeated while it is on, because the game sets some of these again when a match starts.</summary>
    private static void Lighten(UniversalRenderPipelineAsset a)
    {
        if (Plugin.Scale.Value >= 0.4f) a.renderScale = Mathf.Min(Plugin.Scale.Value, 1f);
        a.msaaSampleCount = 1;
        a.shadowDistance = Mathf.Min(a.shadowDistance, 60f);
        a.shadowCascadeCount = 1;
        a.maxAdditionalLightsCount = 1;
        a.supportsCameraOpaqueTexture = false;
        a.m_SoftShadowsSupported = false;
        a.m_SupportsLightCookies = false;
        a.hdrColorBufferPrecision = HDRColorBufferPrecision._32Bits;
        a.gpuResidentDrawerMode = GPUResidentDrawerMode.Disabled;
    }
}
