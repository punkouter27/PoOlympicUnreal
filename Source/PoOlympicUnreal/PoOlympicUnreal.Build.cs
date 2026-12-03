using System;
using System.Diagnostics;
using System.IO;
using UnrealBuildTool;

public class PoOlympicUnreal : ModuleRules
{
	public PoOlympicUnreal(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"DeveloperSettings"
		});

		PrivateDependencyModuleNames.AddRange(new string[]
		{
			"NNE",
			"Json",
			"JsonUtilities",
			"Slate",
			"SlateCore",
			"InputCore",
			"AudioMixer"
		});

		// Include repo root so Source/PoOlympicUnreal can include generated `unite/<id>.gen.h` (R26)
		string RepoRoot = Path.GetFullPath(Path.Combine(ModuleDirectory, "..", ".."));
		PrivateIncludePaths.Add(RepoRoot);

		// Wire URLab when Plugins/UnrealRoboticsLab has been provisioned by scripts/setup_urlab.ps1
		string UrlabDir = Path.Combine(RepoRoot, "Plugins", "UnrealRoboticsLab");
		if (Directory.Exists(UrlabDir))
		{
			PublicDependencyModuleNames.Add("URLab");
			PublicDefinitions.Add("POOLYMPIC_WITH_URLAB=1");
		}
		else
		{
			PublicDefinitions.Add("POOLYMPIC_WITH_URLAB=0");
		}

		string Stamp = DateTime.UtcNow.ToString("yyMMdd");
		try
		{
			var Git = Process.Start(new ProcessStartInfo("git", "log -1 --format=%ct")
			{
				WorkingDirectory = RepoRoot,
				RedirectStandardOutput = true,
				UseShellExecute = false,
				CreateNoWindow = true
			});
			string Out = Git.StandardOutput.ReadToEnd().Trim();
			Git.WaitForExit();
			if (Git.ExitCode == 0 && long.TryParse(Out, out long Secs))
			{
				Stamp = DateTimeOffset.FromUnixTimeSeconds(Secs).UtcDateTime.ToString("yyMMdd");
			}
		}
		catch (Exception) {}

		PublicDefinitions.Add("POOLYMPIC_BUILD_VERSION=\"" + Stamp + "\"");
	}
}
