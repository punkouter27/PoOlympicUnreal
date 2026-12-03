#include "OlympicGameMode.h"
#include "OlympicCompetitionSubsystem.h"
#include "OlympicHeatDirector.h"
#include "OlympicMenuSlate.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Kismet/GameplayStatics.h"

AOlympicGameMode::AOlympicGameMode()
{
	HUDClass = AOlympicHUD::StaticClass();
}

void AOlympicHUD::BeginPlay()
{
	Super::BeginPlay();
	if (IsRunningCommandlet() || !GEngine || !GEngine->GameViewport)
	{
		return;
	}

	UOlympicCompetitionSubsystem* Comp = GetGameInstance() ? GetGameInstance()->GetSubsystem<UOlympicCompetitionSubsystem>() : nullptr;
	AOlympicHeatDirector* Dir = Cast<AOlympicHeatDirector>(UGameplayStatics::GetActorOfClass(GetWorld(), AOlympicHeatDirector::StaticClass()));
	const FString MapName = GetWorld() ? GetWorld()->GetMapName() : FString();
	const bool bMenu = (Dir && Dir->bIsMainMenuMap) || MapName.Contains(TEXT("L_MainMenu"));

	OverlayWidget = SNew(SOlympicOverlayWidget)
		.Competition(Comp)
		.Director(Dir)
		.bIsMainMenu(bMenu);

	GEngine->GameViewport->AddViewportWidgetContent(OverlayWidget.ToSharedRef(), 10);
}

void AOlympicHUD::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (OverlayWidget.IsValid() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(OverlayWidget.ToSharedRef());
	}
	OverlayWidget.Reset();
	Super::EndPlay(EndPlayReason);
}

void AOlympicHUD::ToggleDiagOverlay()
{
	bShowDiag = !bShowDiag;
	if (OverlayWidget.IsValid())
	{
		OverlayWidget->SetDiagVisible(bShowDiag);
	}
}

void AOlympicHUD::DrawHUD()
{
	Super::DrawHUD();
}
