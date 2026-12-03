#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "OlympicGameMode.generated.h"

class SOlympicOverlayWidget;

UCLASS()
class POOLYMPICUNREAL_API AOlympicHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void DrawHUD() override;

	void ToggleDiagOverlay();
	bool IsDiagVisible() const { return bShowDiag; }

private:
	bool bShowDiag = false;
	TSharedPtr<SOlympicOverlayWidget> OverlayWidget;
};

UCLASS()
class POOLYMPICUNREAL_API AOlympicGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AOlympicGameMode();
};
