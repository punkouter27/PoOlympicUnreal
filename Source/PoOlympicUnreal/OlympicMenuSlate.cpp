#include "OlympicMenuSlate.h"
#include "OlympicCompetitionSubsystem.h"
#include "OlympicHeatDirector.h"
#include "Kismet/GameplayStatics.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/Layout/SWrapBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

static FString MapNameForEvent(int32 EventNumber)
{
	switch (EventNumber)
	{
	case 1:  return TEXT("E01_IronPedestal");
	case 5:  return TEXT("E05_GustGauntlet");
	case 8:  return TEXT("E08_30mAllFours");
	case 9:  return TEXT("E09_InvertedSprint");
	case 10: return TEXT("E10_CrabShuffle");
	case 11: return TEXT("E11_SlalomSprint");
	case 12: return TEXT("E12_360Turntable");
	case 13: return TEXT("E13_SteeplechaseJog");
	case 14: return TEXT("E14_AlpineRamp");
	case 19: return TEXT("E19_TerminalVelocity");
	case 27: return TEXT("E27_ResurrectionDash");
	default: return TEXT("E01_IronPedestal");
	}
}

void SOlympicOverlayWidget::Construct(const FArguments& InArgs)
{
	Competition = InArgs._Competition;
	Director = InArgs._Director;
	bIsMainMenu = InArgs._bIsMainMenu;

	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		.Padding(16.0f)
		[
			bIsMainMenu ? BuildMainMenuUI() : BuildInHeatHUD()
		]
		// Bottom-docked /diag telemetry strip (toggled via Tab or button)
		+ SOverlay::Slot()
		.HAlign(HAlign_Fill)
		.VAlign(VAlign_Bottom)
		.Padding(16.0f)
		[
			SNew(SBorder)
			.Visibility_Lambda([this]() { return bShowDiag ? EVisibility::Visible : EVisibility::Collapsed; })
			.BorderBackgroundColor(FLinearColor(0.04f, 0.08f, 0.14f, 0.92f))
			.Padding(10.0f)
			[
				SNew(STextBlock)
				.ColorAndOpacity(FLinearColor(0.25f, 0.95f, 0.58f, 1.0f))
				.Text_Lambda([this]()
				{
					const FString Status = Competition.IsValid() ? Competition->GetLastPolicyStatus() : TEXT("N/A");
					return FText::FromString(FString::Printf(
						TEXT("[/diag] UNITE v3.1 | 131->28 NNE CPU | iface=baa53c0e2ab34bc8 | MuJoCo 4.1.0 (URLab=%d) | Chaos=OFF | FootIK<=2cm | %s"),
						POOLYMPIC_WITH_URLAB, *Status));
				})
			]
		]
	];
}

void SOlympicOverlayWidget::LaunchEventMap(int32 EventNumber)
{
	if (!Director.IsValid() || !Director->GetWorld()) return;
	UGameplayStatics::OpenLevel(Director->GetWorld(), FName(*MapNameForEvent(EventNumber)));
}

TSharedRef<SWidget> SOlympicOverlayWidget::BuildMainMenuUI()
{
	const TArray<EUniteCreatureId> Cast = {
		EUniteCreatureId::UnitreeR1A5, EUniteCreatureId::Matt, EUniteCreatureId::Zombie, EUniteCreatureId::Grandma, EUniteCreatureId::Kim
	};

	TSharedRef<SHorizontalBox> RosterRow = SNew(SHorizontalBox);
	for (EUniteCreatureId Cid : Cast)
	{
		RosterRow->AddSlot().FillWidth(1.0f).Padding(3.0f)
		[
			SNew(SButton)
			.OnClicked_Lambda([this, Cid]()
			{
				if (Director.IsValid()) Director->NotifyUserInput();
				if (Competition.IsValid()) Competition->SetAllEntrants(Cid);
				return FReply::Handled();
			})
			[
				SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
				[
				SNew(STextBlock)
				.Justification(ETextJustify::Center)
				.Text_Lambda([this, Cid]()
				{
					const float Elo = Competition.IsValid() ? Competition->GetElo(Cid) : 1000.0f;
					return FText::FromString(FString::Printf(TEXT("%s\nELO %.0f"), *FUniteContractBridge::ToDisplayName(Cid), Elo));
				})
				]
			]
		];
	}

	TSharedRef<SHorizontalBox> LaneRow = SNew(SHorizontalBox);
	for (int32 i = 0; i < UOlympicCompetitionSubsystem::kEntrantCount; ++i)
	{
		LaneRow->AddSlot().FillWidth(1.0f).Padding(2.0f)
		[
			SNew(SButton)
			.OnClicked_Lambda([this, i]()
			{
				if (Director.IsValid()) Director->NotifyUserInput();
				if (Competition.IsValid()) Competition->CycleEntrantSlot(i);
				return FReply::Handled();
			})
			[
				SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
				[
				SNew(STextBlock)
				.Justification(ETextJustify::Center)
				.Text_Lambda([this, i]()
				{
					if (!Competition.IsValid() || !Competition->GetEntrants().IsValidIndex(i)) return FText::FromString(TEXT("BYE"));
					const EUniteCreatureId C = Competition->GetEntrants()[i];
					return FText::FromString(FString::Printf(TEXT("%s\n%s"),
						*UOlympicCompetitionSubsystem::MakeLaneLabel(C, i),
						*FUniteContractBridge::ToDisplayName(C)));
				})
				]
			]
		];
	}

	TSharedRef<SVerticalBox> EventList = SNew(SVerticalBox);
	if (Competition.IsValid())
	{
		for (const FOlympicEventDef& Ev : Competition->GetPlayableEvents())
		{
			const int32 EvNum = Ev.Number;
			EventList->AddSlot().AutoHeight().Padding(2.0f)
			[
				SNew(SButton)
				.OnClicked_Lambda([this, EvNum]()
				{
					if (Director.IsValid()) Director->NotifyUserInput();
					SelectedEventNumber = EvNum;
					return FReply::Handled();
				})
				[
					SNew(STextBlock)
					.Text_Lambda([this, EvNum, Name = Ev.DisplayName, Skill = Ev.Skill]()
					{
						const TCHAR* Prefix = (SelectedEventNumber == EvNum) ? TEXT("> ") : TEXT("  ");
						return FText::FromString(FString::Printf(TEXT("%sE%02d  %s  (%s)"), Prefix, EvNum, *Name, *Skill));
					})
				]
			];
		}
	}

	return SNew(SBorder)
		.BorderBackgroundColor(FLinearColor(0.05f, 0.09f, 0.17f, 0.88f))
		.Padding(16.0f)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 0.0f, 0.0f, 8.0f)
			[
				SNew(STextBlock)
				.AutoWrapText(true)
				.ColorAndOpacity(FLinearColor(0.96f, 0.78f, 0.25f, 1.0f))
				.Text(FText::FromString(TEXT("PoOlympicUnreal — UNITE v3.1 Virtual Stadium (5 Athletes · 11 Events)")))
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 4.0f)
			[
				RosterRow
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 4.0f)
			[
				LaneRow
			]
			+ SVerticalBox::Slot().FillHeight(1.0f).Padding(0.0f, 8.0f)
			[
				SNew(SScrollBox)
				+ SScrollBox::Slot()
				[
					EventList
				]
			]
			+ SVerticalBox::Slot().AutoHeight().Padding(0.0f, 8.0f, 0.0f, 24.0f)
			[
				SNew(SWrapBox).UseAllottedSize(true)
				+ SWrapBox::Slot().Padding(4.0f)
				[
					SNew(SButton)
					.OnClicked_Lambda([this]()
					{
						if (Competition.IsValid()) Competition->BeginSingleEvent(SelectedEventNumber);
						LaunchEventMap(SelectedEventNumber);
						return FReply::Handled();
					})
					[ SNew(STextBlock).Text(FText::FromString(TEXT("PLAY SELECTED"))) ]
				]
				+ SWrapBox::Slot().Padding(4.0f)
				[
					SNew(SButton)
					.OnClicked_Lambda([this]()
					{
						if (Competition.IsValid()) Competition->BeginRunAllSeries();
						LaunchEventMap(1);
						return FReply::Handled();
					})
					[ SNew(STextBlock).Text(FText::FromString(TEXT("RUN ALL 11"))) ]
				]
				+ SWrapBox::Slot().Padding(4.0f)
				[
					SNew(SButton)
					.OnClicked_Lambda([this]()
					{
						if (Competition.IsValid()) Competition->BeginIdleDemo();
						LaunchEventMap(1);
						return FReply::Handled();
					})
					[ SNew(STextBlock).Text(FText::FromString(TEXT("DEMO MODE"))) ]
				]
				+ SWrapBox::Slot().Padding(4.0f)
				[
					SNew(SButton)
					.OnClicked_Lambda([this]()
					{
						ToggleDiagVisible();
						return FReply::Handled();
					})
					[ SNew(STextBlock).Text(FText::FromString(TEXT("/diag"))) ]
				]
				+ SWrapBox::Slot().Padding(4.0f)
				[
					SNew(SButton)
					.OnClicked_Lambda([this]()
					{
						if (Competition.IsValid()) Competition->ResetSave();
						return FReply::Handled();
					})
					[ SNew(STextBlock).Text(FText::FromString(TEXT("RESET ELO"))) ]
				]
			]
		];
}

TSharedRef<SWidget> SOlympicOverlayWidget::BuildInHeatHUD()
{
	return SNew(SVerticalBox)
		+ SVerticalBox::Slot().AutoHeight()
		[
			SNew(SBorder)
			.BorderBackgroundColor(FLinearColor(0.05f, 0.09f, 0.17f, 0.80f))
			.Padding(10.0f)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().FillWidth(1.0f)
				[
					SNew(STextBlock)
					.ColorAndOpacity(FLinearColor(0.95f, 0.96f, 1.0f, 1.0f))
					.Text_Lambda([this]()
					{
						const int32 EvNum = Director.IsValid() ? Director->EventNumber : 1;
						const float Sec = Director.IsValid() ? Director->HeatElapsedSec : 0.0f;
						const FString Phase = Director.IsValid() ? Director->GetPhaseLabel() : TEXT("LIVE");
						const FString Cam = Director.IsValid() ? Director->GetCameraModeLabel() : TEXT("Leader Track");
						const FOlympicEventDef* Ev = Competition.IsValid() ? Competition->FindEvent(EvNum) : nullptr;
						const FString Name = Ev ? Ev->DisplayName : TEXT("Stadium Event");
						return FText::FromString(FString::Printf(TEXT("E%02d %s  |  %s  |  %.1fs  |  Cam: %s"),
							EvNum, *Name, *Phase, Sec, *Cam));
					})
				]
				+ SHorizontalBox::Slot().AutoWidth().Padding(3.0f)
				[
					SNew(SButton)
					.OnClicked_Lambda([this]() { if (Director.IsValid()) Director->CycleCameraMode(); return FReply::Handled(); })
					[ SNew(STextBlock).Text(FText::FromString(TEXT("Cam [C]"))) ]
				]
				+ SHorizontalBox::Slot().AutoWidth().Padding(3.0f)
				[
					SNew(SButton)
					.OnClicked_Lambda([this]() { if (Director.IsValid()) Director->TriggerInstantReplay(); return FReply::Handled(); })
					[ SNew(STextBlock).Text(FText::FromString(TEXT("Replay [R]"))) ]
				]
				+ SHorizontalBox::Slot().AutoWidth().Padding(3.0f)
				[
					SNew(SButton)
					.OnClicked_Lambda([this]() { if (Director.IsValid()) Director->ToggleDebugProxies(); return FReply::Handled(); })
					[ SNew(STextBlock).Text(FText::FromString(TEXT("Proxy"))) ]
				]
				+ SHorizontalBox::Slot().AutoWidth().Padding(3.0f)
				[
					SNew(SButton)
					.OnClicked_Lambda([this]() { ToggleDiagVisible(); return FReply::Handled(); })
					[ SNew(STextBlock).Text(FText::FromString(TEXT("/diag"))) ]
				]
				+ SHorizontalBox::Slot().AutoWidth().Padding(3.0f)
				[
					SNew(SButton)
					.OnClicked_Lambda([this]()
					{
						if (Competition.IsValid()) Competition->ReturnToMenu(false);
						if (Director.IsValid() && Director->GetWorld())
						{
							UGameplayStatics::OpenLevel(Director->GetWorld(), TEXT("L_MainMenu"));
						}
						return FReply::Handled();
					})
					[ SNew(STextBlock).Text(FText::FromString(TEXT("Menu [Esc]"))) ]
				]
			]
		];
}
