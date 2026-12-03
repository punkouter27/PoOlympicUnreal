#include "PoOlympicUnreal.h"

DEFINE_LOG_CATEGORY(LogPoOlympic);

void FPoOlympicUnrealModule::StartupModule()
{
	UE_LOG(LogPoOlympic, Log, TEXT("PoOlympicUnreal module started (build %s, URLab=%d, UNITE v3.1 / MuJoCo 4.1.0)"),
		TEXT(POOLYMPIC_BUILD_VERSION), POOLYMPIC_WITH_URLAB);
}

void FPoOlympicUnrealModule::ShutdownModule()
{
	UE_LOG(LogPoOlympic, Log, TEXT("PoOlympicUnreal module shut down."));
}

IMPLEMENT_PRIMARY_GAME_MODULE(FPoOlympicUnrealModule, PoOlympicUnreal, "PoOlympicUnreal");
