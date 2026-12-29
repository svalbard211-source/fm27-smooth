using System.Collections.Generic;
using System.IO;
using BepInEx;

namespace FM27Smooth;

/// <summary>
/// The lighter crowd and shaders were made by Install from the player's game files. After an update of the
/// game they may no longer fit: those whose source changed are left out until Install is opened again.
/// </summary>
internal static class Made
{
    private static HashSet<string> _current;

    /// <summary>True when at least one source changed since Install.</summary>
    internal static bool Outdated { get { Read(); return _outdated; } }
    private static bool _outdated;

    internal static bool ForThisGame(string name) { Read(); return _current.Contains(name); }

    private static void Read()
    {
        if (_current != null) return;
        _current = new HashSet<string>();
        var list = Path.Combine(Plugin.Folder, "made-from.txt");
        if (!File.Exists(list)) return;
        foreach (var line in File.ReadAllLines(list)) // name, source, size of the source
        {
            var part = line.Split('\t');
            if (part.Length != 3) continue;
            var source = new FileInfo(Path.Combine(Paths.GameRootPath, part[1]));
            if (source.Exists && source.Length.ToString() == part[2]) _current.Add(part[0]);
            else _outdated = true;
        }
        if (_outdated) Plugin.Logger.LogWarning("The game was updated: open Install again.");
    }
}
