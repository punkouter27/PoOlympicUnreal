#pragma once

#include "CoreMinimal.h"
#include "Widgets/SCompoundWidget.h"

class UOlympicCompetitionSubsystem;
class AOlympicHeatDirector;

/**
 * Responsive Desktop + Mobile interactive Slate UI overlay (Main Menu + Live Broadcast HUD + /diag).
 * Scales cleanly via UIScaleRule=ShortestSide (Config/DefaultEngine.ini).
 */
class POOLYMPICUNREAL_API SOlympicOverlayWidget : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SOlympicOverlayWidget)
		: _Competition(nullptr)
		, _Director(nullptr)
		, _bIsMainMenu(true)
	{}
		SLATE_ARGUMENT(UOlympicCompetitionSubsystem*, Competition)
		SLATE_ARGUMENT(AOlympicHeatDirector*, Director)
		SLATE_ARGUMENT(bool, bIsMainMenu)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	void SetDiagVisible(bool bVisible) { bShowDiag = bVisible; }
	void ToggleDiagVisible() { bShowDiag = !bShowDiag; }

private:
	TSharedRef<SWidget> BuildMainMenuUI();
	TSharedRef<SWidget> BuildInHeatHUD();
	void LaunchEventMap(int32 EventNumber);

	TWeakObjectPtr<UOlympicCompetitionSubsystem> Competition;
	TWeakObjectPtr<AOlympicHeatDirector> Director;
	bool bIsMainMenu = true;
	bool bShowDiag = false;
	bool bShowRecords = false;
	int32 SelectedEventNumber = 1;
};
