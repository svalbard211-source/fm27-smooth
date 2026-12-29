using System.Collections.Generic;
using Il2CppInterop.Runtime.InteropTypes.Arrays;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;
using Object = UnityEngine.Object;

namespace FM27Smooth;

/// <summary>
/// The lighter look. The game's own render settings are never edited: a copy is changed and used in their
/// place while the switch is on. Nothing is written to the game's files.
/// </summary>
internal static class Look
{
    private static UniversalRenderPipelineAsset _original, _copy;
    private static float _lodBias, _meshLod;
    private static int _limit;
    private const string Mark = " (FM27 Smooth)";
    private static readonly Dictionary<int, UniversalRenderPipelineAsset> Originals = new(); // per Graphics Quality
    internal static bool Applied => _original != null;
    internal static bool InMatch;
    /// <summary>Whether this Graphics Quality sets the exposure by itself, and darkens the shade.</summary>
    internal static bool OwnExposure { get; private set; }
    internal static bool SoftSun { get; private set; }

    /// <summary>The name of the game's own render settings, for the Graphics Quality chosen.</summary>
    internal static string Level
    {
        get
        {
            var name = _original != null ? _original.name : QualitySettings.renderPipeline?.name ?? "";
            return name.Replace(Mark, "");
        }
    }

    internal static void Refresh()
    {
        // Only while a match is shown in 3D: the menus of the game are left alone.
        bool match = Plugin.On.Value && Changes.Watched && MatchShown();
        InMatch = match || MatchShown();
        if (!match) { Restore(); return; }
        // The game draws its interface in a separate picture, then lays it over the match: two more 4K steps.
        if (!_interfaceDirect) Interface(true);
        Programs.Load(Plugin.Folder);
        Direct.Set(true);
        var current = QualitySettings.renderPipeline?.TryCast<UniversalRenderPipelineAsset>();
        if (current == null) return;
        int level = QualitySettings.GetQualityLevel();
        if (_copy == null && current.name.EndsWith(Mark))
        {
            // A copy left behind: put the game's own settings back first.
            if (!Originals.TryGetValue(level, out var own) || own == null) return;
            QualitySettings.renderPipeline = current = own;
        }
        Programs.Use();
        Sun.Find();
        Scene.Use();
        Crowd.Use();
        if (_copy == null || current.Pointer != _copy.Pointer)
        {
            // First time, or the player chose another Graphics Quality.
            if (_original != null) Forget();
            _original = Originals[level] = current;
            _copy = Copy(current);
            Sun.Again();
            _lodBias = QualitySettings.lodBias;
            _meshLod = QualitySettings.meshLodThreshold;
            _limit = 0;
            QualitySettings.renderPipeline = _copy;
            Plugin.Logger.LogInfo("On, over " + current.name);
        }
        Lighten(_copy);
        Smoothing(Programs.HasLastSteps);
        QualitySettings.lodBias = Mathf.Min(_lodBias, 1f);
        // Some levels stop at 60 images per second. The player's own limit in Custom is kept when it is higher.
        int limit = Application.targetFrameRate, screen = (int)System.Math.Ceiling(Screen.currentResolution.refreshRateRatio.value);
        if (limit > 0 && limit < screen) { _limit = limit; Application.targetFrameRate = screen; }
        QualitySettings.meshLodThreshold = 100f; // simpler stewards and photographers
    }

    private static AntialiasingMode _smoothing;
    private static bool _smoothingOurs;

    /// <summary>Our colour step smooths edges itself: the game's own step is not needed.</summary>
    private static void Smoothing(bool ours)
    {
        if (_camera == null) { _smoothingOurs = false; return; }
        var data = _camera.GetComponent<UniversalAdditionalCameraData>();
        if (data == null) return;
        if (ours && data.antialiasing != AntialiasingMode.None)
        {
            _smoothing = data.antialiasing;
            data.antialiasing = AntialiasingMode.None;
            _smoothingOurs = true;
        }
        else if (!ours && _smoothingOurs)
        {
            data.antialiasing = _smoothing;
            _smoothingOurs = false;
        }
    }

    private static Camera _camera;
    private static bool _interfaceDirect;

    private static void Interface(bool direct)
    {
        _interfaceDirect = direct;
        var step = Object.FindFirstObjectByType<UIPostProcessing>();
        if (step == null || !step.enabled || step.m_texture == null || step.m_targetElement == null) return;
        for (int i = 0; i < step.m_panels.Count; i++)
        {
            step.m_panels[i].targetTexture = direct ? null : step.m_texture;
            step.m_panels[i].clearColor = !direct; // the match is already in the screen's picture
        }
        step.m_targetElement.style.display = direct ? DisplayStyle.None : DisplayStyle.Flex;
    }

    private static bool MatchShown()
    {
        if (_camera == null)
        {
            var found = GameObject.Find("MatchPlaybackController/MainCamera");
            _camera = found == null ? null : found.GetComponent<Camera>();
        }
        return _camera != null && _camera.isActiveAndEnabled && _camera.targetTexture == null;
    }

    internal static void Restore()
    {
        Direct.Set(false);
        Programs.Restore();
        Scene.Restore();
        Exposure.Restore();
        Sun.Restore();
        ImageSize.Again();
        Crowd.Restore();
        Smoothing(false);
        if (_interfaceDirect) Interface(false);
        if (_original == null) return;
        Plugin.Logger.LogInfo("Off, back to " + _original.name);
        GiveBack();
    }

    /// <summary>Puts the game's own render settings back in place, and nothing else.</summary>
    internal static void GiveBack()
    {
        if (_original == null) return;
        var current = QualitySettings.renderPipeline;
        if (current != null && _copy != null && current.Pointer == _copy.Pointer)
        {
            QualitySettings.renderPipeline = _original;
            QualitySettings.lodBias = _lodBias;
            QualitySettings.meshLodThreshold = _meshLod;
            if (_limit > 0) Application.targetFrameRate = _limit;
        }
        _limit = 0;
        Forget();
    }

    private static void Forget()
    {
        foreach (var o in Owned) if (o != null) Object.Destroy(o);
        Owned.Clear();
        _copy = _original = null;
    }

    private static UniversalRenderPipelineAsset Copy(UniversalRenderPipelineAsset source)
    {
        var copy = Own(Object.Instantiate(source));
        copy.name = source.name + Mark;
        OwnExposure = SoftSun = false;
        // The original keeps its own list of renderers.
        var renderers = new Il2CppReferenceArray<ScriptableRendererData>(source.m_RendererDataList.Length);
        for (int i = 0; i < renderers.Length; i++)
        {
            var original = source.m_RendererDataList[i];
            if (original == null) continue;
            var data = Own(Object.Instantiate(original));
            for (int k = data.m_RendererFeatures.Count - 1; k >= 0; k--)
            {
                var feature = data.m_RendererFeatures[k];
                var kind = feature == null ? "" : feature.GetIl2CppType().Name;
                if (kind == "BeautifyRendererFeature") OwnExposure = feature.isActive;
                if (kind == "UmbraRenderFeature") SoftSun = feature.isActive;
                if (kind != "DecalRendererFeature" && kind != "ColorblindRendererFeature")
                {
                    data.m_RendererFeatures.RemoveAt(k);
                    continue;
                }
                var own = Own(Object.Instantiate(feature));
                own.name = feature.name;
                data.m_RendererFeatures[k] = own;
                var decals = own.TryCast<DecalRendererFeature>();
                if (decals == null) continue;
                decals.m_Settings.technique = DecalTechniqueOption.DBuffer;
                decals.m_Settings.decalLayers = false;
            }
            var universal = data.TryCast<UniversalRendererData>();
            if (universal != null)
            {
                universal.m_PrepassLayerMask = new LayerMask { m_Mask = 0 };
                universal.m_OpaqueLayerMask = new LayerMask { m_Mask = -1 }; // the pitch, in one simple step
                if (Programs.HasLastSteps)
                {
                    universal.postProcessData = Own(Object.Instantiate(universal.postProcessData));
                    Programs.SetLastSteps(universal.postProcessData);
                }
            }
            renderers[i] = data;
        }
        copy.m_RendererDataList = renderers;
        copy.m_VolumeProfile = Glow();
        return copy;
    }

    /// <summary>The glow around bright lights, on a smaller image and in fewer steps.</summary>
    private static VolumeProfile Glow()
    {
        var profile = Own(ScriptableObject.CreateInstance<VolumeProfile>());
        var bloom = profile.Add<Bloom>(false);
        bloom.highQualityFiltering.Override(false);
        bloom.downscale.Override(BloomDownscaleMode.Quarter);
        bloom.maxIterations.Override(4);
        return profile;
    }

    private static readonly List<Object> Owned = new();

    private static T Own<T>(T o) where T : Object
    {
        o.hideFlags = HideFlags.HideAndDontSave;
        Owned.Add(o);
        return o;
    }

    /// <summary>Repeated while it is on, because the game sets some of these again when a match starts.</summary>
    private static void Lighten(UniversalRenderPipelineAsset a)
    {
        a.renderScale = ImageSize.Scale(_original);
        a.msaaSampleCount = 1;
        a.shadowDistance = Mathf.Min(_original.shadowDistance, Sun.Shines ? 200f : 60f);
        a.shadowCascadeCount = 1;
        a.maxAdditionalLightsCount = 1;
        a.supportsCameraOpaqueTexture = false;
        a.m_SoftShadowsSupported = false;
        a.m_SupportsLightCookies = false;
        a.hdrColorBufferPrecision = HDRColorBufferPrecision._32Bits;
        a.gpuResidentDrawerMode = GPUResidentDrawerMode.Disabled;
        if (Programs.HasLastSteps)
        {
            a.upscalingFilter = UpscalingFilterSelection.Point;
            a.colorGradingLutSize = 33; // tells our colour step to smooth edges too
        }
        a.m_AllowPostProcessAlphaOutput = false;
        a.m_AdditionalLightsShadowmapResolution = UnityEngine.Rendering.Universal.ShadowResolution._4096;
        a.m_AdditionalLightsShadowResolutionTierLow = 2048;
    }
}
