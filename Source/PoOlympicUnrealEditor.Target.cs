using UnrealBuildTool;

public class PoOlympicUnrealEditorTarget : TargetRules
{
	public PoOlympicUnrealEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.V7;
		IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_8;
		ExtraModuleNames.Add("PoOlympicUnreal");
	}
}
