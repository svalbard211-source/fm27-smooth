using System;
using System.Runtime.InteropServices;
using UnityEngine;

namespace FM27Smooth;

/// <summary>
/// Unity draws a full-screen game into its own picture, then copies that picture to the screen's one. In 4K the
/// copy alone takes about 0.9 ms on an integrated graphics chip. While a match is shown, this sends the last
/// drawing steps straight to the screen's picture and leaves the copy out. The image is the same, pixel for pixel.
/// </summary>
internal static unsafe class Direct
{
    private const int SetRenderTargets = 33; // position in ID3D11DeviceContext
    private const int Typeless = 27, Unorm = 28, Srgb = 29; // DXGI_FORMAT_R8G8B8A8_*

    [DllImport("kernel32.dll")] private static extern bool VirtualProtect(IntPtr address, nint size, uint protect, out uint old);

    private delegate void SetTargets(IntPtr context, int n, IntPtr* views, IntPtr depth);
    private static SetTargets _hook; // must stay referenced
    private static IntPtr _device, _context, _original, _own, _screen, _view;
    private static void** _table;
    private static int _width, _height, _failures;
    private static bool _drawing;
    private static volatile bool _on;

    internal static void Set(bool on)
    {
        if (on && _failures < 3 && Install()) { _width = Screen.width; _height = Screen.height; _on = true; }
        else _on = false;
    }

    private static bool Install()
    {
        if (_table != null) return true;
        if (SystemInfo.graphicsDeviceType != UnityEngine.Rendering.GraphicsDeviceType.Direct3D11) return false;
        var texture = Texture2D.whiteTexture.GetNativeTexturePtr();
        IntPtr found;
        ((delegate* unmanaged<IntPtr, IntPtr*, void>)Method(texture, 3))(texture, &found);
        _device = found;
        ((delegate* unmanaged<IntPtr, IntPtr*, void>)Method(_device, 40))(_device, &found);
        _context = found;
        _table = *(void***)_context;
        _original = (IntPtr)_table[SetRenderTargets];
        _hook = OnSetRenderTargets;
        Put((void*)Marshal.GetFunctionPointerForDelegate(_hook));
        return true;
    }

    internal static void Remove()
    {
        _on = false;
        if (_table == null) return;
        Put((void*)_original);
        _table = null;
    }

    private static void Put(void* function)
    {
        var entry = (IntPtr)(_table + SetRenderTargets);
        if (!VirtualProtect(entry, 8, 0x40, out var old)) return;
        _table[SetRenderTargets] = function;
        VirtualProtect(entry, 8, old, out _);
    }

    private static IntPtr Method(IntPtr o, int index) => (*(IntPtr**)o)[index];
    private static void Release(IntPtr o) => ((delegate* unmanaged<IntPtr, uint>)Method(o, 2))(o);
    private static void Call(IntPtr c, int n, IntPtr* views, IntPtr depth) =>
        ((delegate* unmanaged<IntPtr, int, IntPtr*, IntPtr, void>)_original)(c, n, views, depth);

    private static void OnSetRenderTargets(IntPtr c, int n, IntPtr* views, IntPtr depth)
    {
        if ((_on || _view != IntPtr.Zero) && c == _context && n == 1 && views != null && views[0] != IntPtr.Zero)
        {
            int* d = stackalloc int[16]; // D3D11_TEXTURE2D_DESC
            var picture = Describe(views[0], d);
            if (d[0] == _width && d[1] == _height && d[3] == 1)
            {
                if (d[4] == Typeless && depth != IntPtr.Zero) // Unity's own picture
                {
                    _drawing = true;
                    if (picture != _own)
                    {
                        // New pictures (screen size changed): the old one is held until here, so that its address
                        // cannot come back and make us use a screen picture that no longer exists.
                        ((delegate* unmanaged<IntPtr, uint>)Method(picture, 1))(picture);
                        if (_own != IntPtr.Zero) Release(_own);
                        _own = picture;
                        _screen = IntPtr.Zero;
                    }
                    if (_view == IntPtr.Zero && _on && _screen != IntPtr.Zero) _view = NewView();
                    if (_view != IntPtr.Zero) { var view = _view; Call(c, 1, &view, depth); return; }
                }
                else if (d[4] == Unorm && depth == IntPtr.Zero && _drawing) // the copy to the screen
                {
                    _drawing = false;
                    _screen = _on ? picture : IntPtr.Zero;
                    if (_view != IntPtr.Zero)
                    {
                        // Kept for one frame only: the screen's picture must be free when its size changes.
                        IntPtr none = IntPtr.Zero;
                        Call(c, 1, &none, IntPtr.Zero);
                        Release(_view);
                        _view = IntPtr.Zero;
                        return;
                    }
                }
            }
        }
        Call(c, n, views, depth);
    }

    private static IntPtr Describe(IntPtr view, int* d)
    {
        IntPtr resource;
        ((delegate* unmanaged<IntPtr, IntPtr*, void>)Method(view, 7))(view, &resource);
        int kind;
        ((delegate* unmanaged<IntPtr, int*, void>)Method(resource, 7))(resource, &kind);
        d[0] = 0;
        if (kind == 3) ((delegate* unmanaged<IntPtr, int*, void>)Method(resource, 10))(resource, d);
        Release(resource); // the view still holds it
        return resource;
    }

    private static IntPtr NewView()
    {
        int* d = stackalloc int[8]; // D3D11_RENDER_TARGET_VIEW_DESC, whole 2D texture
        d[0] = Srgb; d[1] = 4; d[2] = 0;
        IntPtr view = IntPtr.Zero;
        int error = ((delegate* unmanaged<IntPtr, IntPtr, int*, IntPtr*, int>)Method(_device, 9))(_device, _screen, d, &view);
        if (error == 0) return view;
        if (++_failures >= 3) _on = false;
        _screen = IntPtr.Zero;
        return IntPtr.Zero;
    }
}
