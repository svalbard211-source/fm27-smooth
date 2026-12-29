using System;
using Beautify.Universal;
using Il2CppInterop.Runtime;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace FM27Smooth;

/// <summary>
/// The game sets the exposure by itself, like a camera: brighter at night, darker in the sun. Its own way
/// needs two more steps over the whole image. Here a tiny copy of the image is measured five times a second,
/// and the result is given to the colour step, which runs anyway.
/// </summary>
internal static class Exposure
{
    private const int Width = 128, Height = 64;
    private const float Every = 0.2f;
    private const float InSun = 1.09f; // the lighter stands reflect more sun: without this the pitch is darker than in the game

    private static GameObject _object;
    private static VolumeProfile _profile;
    private static ColorAdjustments _colour;
    private static RenderTexture _image, _small;
    private static AsyncGPUReadbackRequest _request;
    private static bool _waiting;
    private static float _next, _searched, _now, _wanted, _own;
    private static int _gone;

    /// <summary>Called for each frame while the lighter look is on.</summary>
    internal static void Update(bool used)
    {
        if (!used) { Restore(); return; }
        if (_object == null)
        {
            if (Time.frameCount < _gone + 5) return; // the game still counts the one just removed
            Create();
        }
        if (_waiting && _request.done)
        {
            _waiting = false;
            if (!_request.hasError) Measure();
        }
        float time = Time.unscaledTime;
        if (!_waiting && time >= _next) { _next = time + Every; Ask(time); }
        if (_wanted <= 0) return;
        var game = Settings();
        float speed = game == null ? 1 : _wanted < _now ? game.eyeAdaptationSpeedToLight.value : game.eyeAdaptationSpeedToDark.value;
        _now = _now <= 0 ? _wanted : Mathf.Lerp(_now, _wanted, Mathf.Clamp01(speed * Time.unscaledDeltaTime));
        _colour.postExposure.Override(_own + Mathf.Log(_now, 2));
    }

    private static Beautify.Universal.Beautify Settings() =>
        VolumeManager.instance.stack?.GetComponent(Il2CppType.Of<Beautify.Universal.Beautify>())?.TryCast<Beautify.Universal.Beautify>();

    private static void Create()
    {
        var game = VolumeManager.instance.stack?.GetComponent(Il2CppType.Of<ColorAdjustments>())?.TryCast<ColorAdjustments>();
        float before = game == null ? 0 : game.postExposure.value;
        _own = before;
        _now = _wanted = 0;
        _profile = ScriptableObject.CreateInstance<VolumeProfile>();
        _profile.hideFlags = HideFlags.HideAndDontSave;
        _colour = _profile.Add<ColorAdjustments>(false);
        _object = new GameObject("FM27 Smooth exposure") { hideFlags = HideFlags.HideAndDontSave };
        var volume = _object.AddComponent<Volume>();
        volume.isGlobal = true;
        volume.priority = 1000;
        volume.sharedProfile = _profile;
    }

    /// <summary>The 3D image as it is before the colour step.</summary>
    private static void Ask(float time)
    {
        if (_image == null || !_image.IsCreated())
        {
            _image = null;
            if (time < _searched) return;
            _searched = time + 1;
            foreach (var o in Resources.FindObjectsOfTypeAll(Il2CppType.Of<RenderTexture>()))
            {
                var texture = o.Cast<RenderTexture>();
                if (texture.name.StartsWith("_CameraTargetAttachment") && texture.IsCreated()) _image = texture;
            }
            if (_image == null) return;
        }
        if (_small == null)
            _small = new RenderTexture(Width, Height, 0, RenderTextureFormat.ARGBHalf) { hideFlags = HideFlags.HideAndDontSave };
        var active = RenderTexture.active;
        Graphics.Blit(_image, _small);
        RenderTexture.active = active;
        _request = AsyncGPUReadback.Request(_small, 0, TextureFormat.RGBAHalf, null);
        _waiting = true;
    }

    private static unsafe void Measure()
    {
        if (_request.layerDataSize != Width * Height * 8) return;
        var p = (Half*)_request.GetDataRaw(0);
        double sum = 0;
        int count = 0;
        for (int i = 0; i < Width * Height; i++, p += 4)
        {
            float light = 0.299f * (float)p[0] + 0.587f * (float)p[1] + 0.114f * (float)p[2];
            if (!(light > 1e-4f) || light > 1e4f) continue;
            sum += Math.Log(1 + light); // the game's own average, not a plain one
            count++;
        }
        if (count < Width * Height / 10) return; // nothing drawn yet
        var game = Settings();
        if (game == null || !game.eyeAdaptation.value) { _wanted = 1; return; }
        float middle = game.eyeAdaptationMiddleGray.value * (Sun.Shines ? InSun : 1);
        _wanted = Mathf.Clamp(middle / (float)(Math.Exp(sum / count) - 1),
            game.eyeAdaptationMinExposure.value, game.eyeAdaptationMaxExposure.value);
    }

    internal static void Restore()
    {
        if (_object == null) return;
        Object.Destroy(_object);
        Object.Destroy(_profile);
        if (_small != null) Object.Destroy(_small);
        _gone = Time.frameCount;
        _object = null; _profile = null; _colour = null; _small = null; _image = null;
        _waiting = false;
        _next = _searched = 0;
    }
}
