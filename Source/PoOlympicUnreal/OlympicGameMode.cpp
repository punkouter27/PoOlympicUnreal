#include "OlympicGameMode.h"
#include "OlympicCompetitionSubsystem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"

AOlympicGameMode::AOlympicGameMode()
{
	HUDClass = AOlympicHUD::StaticClass();
}

void AOlympicHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!Canvas) return;

	const UOlympicCompetitionSubsystem* Comp = GetGameInstance() ? GetGameInstance()->GetSubsystem<UOlympicCompetitionSubsystem>() : nullptr;
	const FLinearColor HeaderCol(0.95f, 0.96f, 0.98f, 1.0f);
	const FLinearColor AccentCol(0.18f, 0.72f, 1.0f, 1.0f);

	DrawText(TEXT("PoOlympicUnreal — UNITE v3.1 (MuJoCo 4.1.0 | Virtual Showcase)"), HeaderCol, 20.0f, 16.0f);
	if (Comp)
	{
		const FString Status = FString::Printf(
			TEXT("Events: %d | R1 ELO: %.0f | Status: %s"),
			Comp->GetPlayableEvents().Num(),
			Comp->GetElo(EUniteCreatureId::UnitreeR1A5),
			*Comp->GetLastPolicyStatus());
		DrawText(Status, AccentCol, 20.0f, 38.0f);
	}

	if (bShowDiag && Comp)
	{
		DrawText(TEXT("[/diag] 131-obs / 28-act NNE CPU | interface=baa53c0e2ab34bc8 | Chaos=OFF | FootIK<=2cm"),
			FLinearColor(0.3f, 0.95f, 0.55f, 1.0f), 20.0f, Canvas->SizeY - 36.0f);
	}
}
