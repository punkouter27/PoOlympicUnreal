#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "OlympicGameMode.generated.h"

UCLASS()
class POOLYMPICUNREAL_API AOlympicHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

	void ToggleDiagOverlay() { bShowDiag = !bShowDiag; }
	bool IsDiagVisible() const { return bShowDiag; }

private:
	bool bShowDiag = false;
};

UCLASS()
class POOLYMPICUNREAL_API AOlympicGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AOlympicGameMode();
};
