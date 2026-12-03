#include "OlympicHeatDirector.h"
#include "OlympicCompetitionSubsystem.h"
#include "PoOlympicUnreal.h"
#include "Camera/CameraActor.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/TargetPoint.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Sound/SoundBase.h"

AOlympicHeatDirector::AOlympicHeatDirector()
{
	PrimaryActorTick.bCanEverTick = true;
}

void AOlympicHeatDirector::BeginPlay()
{
	Super::BeginPlay();

	// Bind existing BroadcastCamera_Main if placed in map, otherwise spawn one
	TArray<AActor*> Cams;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), ACameraActor::StaticClass(), Cams);
	if (Cams.Num() > 0)
	{
		BroadcastCamera = Cast<ACameraActor>(Cams[0]);
	}
	else
	{
		BroadcastCamera = GetWorld()->SpawnActor<ACameraActor>(FVector(-900.0, 0.0, 380.0), FRotator(-18.0, 0.0, 0.0));
	}

	if (APlayerController* PC = UGameplayStatics::GetPlayerController(GetWorld(), 0))
	{
		if (BroadcastCamera)
		{
			PC->SetViewTarget(BroadcastCamera);
		}
		PC->bShowMouseCursor = true;
		PC->bEnableClickEvents = true;
		PC->bEnableMouseOverEvents = true;
	}

	if (bIsPodiumMap)
	{
		CurrentPhase = EHeatPhase::Podium;
		CameraMode = EBroadcastCameraMode::PodiumOrbit;
		PlayCueByAssetPath(TEXT("/Game/Audio/Crowd/crowd_cheer.crowd_cheer"), 0.85f);
		return;
	}

	if (bIsMainMenuMap)
	{
		CurrentPhase = EHeatPhase::Staging;
		CameraMode = EBroadcastCameraMode::WidePack;
		return;
	}

	SpawnLineupAthletes();
	LoadReplayTrajectoryIfPresent();
	CurrentPhase = EHeatPhase::Countdown;
	HeatElapsedSec = 0.0f;
	PlayCueByAssetPath(TEXT("/Game/Audio/Announcer/marks.marks"), 0.9f);
}

void AOlympicHeatDirector::SpawnLineupAthletes()
{
	SpawnedAthletes.Reset();
	LaneAnchorLocations.Init(FVector::ZeroVector, UOlympicCompetitionSubsystem::kEntrantCount);

	// Collect Anchor_E##_L0..L7 target points placed by build_ue_maps.py
	TArray<AActor*> Points;
	UGameplayStatics::GetAllActorsOfClass(GetWorld(), ATargetPoint::StaticClass(), Points);
	for (AActor* P : Points)
	{
		const FString Label = P->GetName();
		for (int32 i = 0; i < UOlympicCompetitionSubsystem::kEntrantCount; ++i)
		{
			const FString Suffix = FString::Printf(TEXT("_L%d"), i);
			if (Label.EndsWith(Suffix))
			{
				LaneAnchorLocations[i] = P->GetActorLocation();
			}
		}
	}

	const UOlympicCompetitionSubsystem* Comp = GetGameInstance() ? GetGameInstance()->GetSubsystem<UOlympicCompetitionSubsystem>() : nullptr;
	for (int32 Lane = 0; Lane < UOlympicCompetitionSubsystem::kEntrantCount; ++Lane)
	{
		const EUniteCreatureId Cid = (Comp && Comp->GetEntrants().IsValidIndex(Lane))
			? Comp->GetEntrants()[Lane]
			: EUniteCreatureId::UnitreeR1A5;
		if (Cid == EUniteCreatureId::Bye)
		{
			SpawnedAthletes.Add(nullptr);
			continue;
		}

		FVector SpawnLoc = LaneAnchorLocations[Lane];
		if (SpawnLoc.IsNearlyZero())
		{
			SpawnLoc = FVector(0.0, (Lane - 3.5) * 110.0, 90.0);
			LaneAnchorLocations[Lane] = SpawnLoc;
		}

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AUniteHumanoidActor* Athlete = GetWorld()->SpawnActor<AUniteHumanoidActor>(SpawnLoc, FRotator::ZeroRotator, Params);
		if (Athlete)
		{
			Athlete->CreatureId = Cid;
			Athlete->LaneIndex = Lane;
			const FString Slug = FUniteContractBridge::ToSlug(Cid);
			const FString MeshPath = FString::Printf(TEXT("/Game/Creatures/%s/SK_%s_Proxy.SK_%s_Proxy"), *Slug, *Slug, *Slug);
			if (USkeletalMesh* LoadedMesh = LoadObject<USkeletalMesh>(nullptr, *MeshPath))
			{
				Athlete->DisplayMesh->SetSkeletalMeshAsset(LoadedMesh);
				Athlete->ProxyMesh->SetSkeletalMeshAsset(LoadedMesh);
			}
		}
		SpawnedAthletes.Add(Athlete);
	}
}

void AOlympicHeatDirector::LoadReplayTrajectoryIfPresent()
{
	LoadedTrajectories.SetNum(UOlympicCompetitionSubsystem::kEntrantCount);
	const FString Specific = FPaths::Combine(FPaths::ProjectDir(), FString::Printf(TEXT("data/replays/e%02d_showcase.ref.json"), EventNumber));
	const FString Fallback = FPaths::Combine(FPaths::ProjectDir(), TEXT("data/replays/e01_showcase.ref.json"));
	const FString Chosen = FPaths::FileExists(Specific) ? Specific : Fallback;

	FString Raw;
	if (!FFileHelper::LoadFileToString(Raw, *Chosen))
	{
		return;
	}
	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		return;
	}
	const TArray<TSharedPtr<FJsonValue>>* LanesArr = nullptr;
	if (!Root->TryGetArrayField(TEXT("lanes"), LanesArr))
	{
		return;
	}

	for (int32 LaneIdx = 0; LaneIdx < FMath::Min(LanesArr->Num(), UOlympicCompetitionSubsystem::kEntrantCount); ++LaneIdx)
	{
		const TSharedPtr<FJsonObject> LaneObj = (*LanesArr)[LaneIdx]->AsObject();
		if (!LaneObj.IsValid()) continue;
		const TArray<TSharedPtr<FJsonValue>>* FramesArr = nullptr;
		if (!LaneObj->TryGetArrayField(TEXT("frames"), FramesArr)) continue;

		const FVector AnchorOffset = LaneAnchorLocations.IsValidIndex(LaneIdx) ? LaneAnchorLocations[LaneIdx] : FVector::ZeroVector;
		for (const TSharedPtr<FJsonValue>& FVal : *FramesArr)
		{
			const TSharedPtr<FJsonObject> FObj = FVal->AsObject();
			if (!FObj.IsValid()) continue;
			const TArray<TSharedPtr<FJsonValue>>* PosArr = nullptr;
			const TArray<TSharedPtr<FJsonValue>>* QuatArr = nullptr;
			if (!FObj->TryGetArrayField(TEXT("xpos"), PosArr) || !FObj->TryGetArrayField(TEXT("xquat"), QuatArr)) continue;

			TArray<FTransform> BodyXforms;
			const int32 N = FMath::Min(PosArr->Num(), QuatArr->Num());
			BodyXforms.Reserve(N);
			for (int32 b = 0; b < N; ++b)
			{
				const TArray<TSharedPtr<FJsonValue>>& P = (*PosArr)[b]->AsArray();
				const TArray<TSharedPtr<FJsonValue>>& Q = (*QuatArr)[b]->AsArray();
				if (P.Num() >= 3 && Q.Num() >= 4)
				{
					FTransform T = FUniteContractBridge::MjToUETransform(
						FVector(P[0]->AsNumber(), P[1]->AsNumber(), P[2]->AsNumber()),
						Q[0]->AsNumber(), Q[1]->AsNumber(), Q[2]->AsNumber(), Q[3]->AsNumber());
					T.AddToTranslation(AnchorOffset);
					BodyXforms.Add(T);
				}
			}
			if (BodyXforms.Num() > 0)
			{
				LoadedTrajectories[LaneIdx].FramesUE.Add(MoveTemp(BodyXforms));
			}
		}
	}
}

void AOlympicHeatDirector::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// 30-second Idle Demo Mode on Main Menu (PRD §3.3)
	if (bIsMainMenuMap)
	{
		IdleElapsedSec += FMath::Min(DeltaSeconds, 0.25f);
		if (IdleElapsedSec >= UOlympicCompetitionSubsystem::kDefaultIdleDemoSec)
		{
			IdleElapsedSec = 0.0f;
			if (UOlympicCompetitionSubsystem* Comp = GetGameInstance() ? GetGameInstance()->GetSubsystem<UOlympicCompetitionSubsystem>() : nullptr)
			{
				Comp->BeginIdleDemo();
				UGameplayStatics::OpenLevel(GetWorld(), TEXT("E01_IronPedestal"));
			}
		}
		UpdateBroadcastCamera(DeltaSeconds);
		return;
	}

	if (CurrentPhase == EHeatPhase::Podium)
	{
		HeatElapsedSec += DeltaSeconds;
		UpdateBroadcastCamera(DeltaSeconds);
		return;
	}

	if (CurrentPhase == EHeatPhase::InstantReplay)
	{
		ReplayCursor01 += DeltaSeconds * 0.15f; // slow-motion replay
		if (ReplayCursor01 >= 1.0f)
		{
			ReplayCursor01 = 0.0f;
			CurrentPhase = EHeatPhase::ActiveHeat;
			CameraMode = EBroadcastCameraMode::LeaderTrack;
		}
		for (AUniteHumanoidActor* Athlete : SpawnedAthletes)
		{
			if (Athlete) Athlete->SetReplayPlayback(true, ReplayCursor01);
		}
		UpdateBroadcastCamera(DeltaSeconds);
		return;
	}

	HeatElapsedSec += DeltaSeconds;
	if (CurrentPhase == EHeatPhase::Countdown && HeatElapsedSec >= 1.5f)
	{
		CurrentPhase = EHeatPhase::ActiveHeat;
	}

	// Fixed-step 50 Hz sim, variable-rate interpolated render (R32: never extrapolate)
	constexpr double ControlDt = static_cast<double>(FUniteContractBridge::kControlDt);
	SimAccumulatorSec += static_cast<double>(FMath::Min(DeltaSeconds, 0.1f));
	while (SimAccumulatorSec >= ControlDt)
	{
		StepFixed50Hz();
		SimAccumulatorSec -= ControlDt;
	}

	const float Alpha = FMath::Clamp(static_cast<float>(SimAccumulatorSec / ControlDt), 0.0f, 1.0f);
	for (AUniteHumanoidActor* Athlete : SpawnedAthletes)
	{
		if (Athlete) Athlete->ApplyInterpolatedPose(Alpha);
	}

	UpdateBroadcastCamera(DeltaSeconds);
}

void AOlympicHeatDirector::StepFixed50Hz()
{
	const double SimTime = static_cast<double>(SimTickIndex) * static_cast<double>(FUniteContractBridge::kControlDt);
	for (int32 Lane = 0; Lane < SpawnedAthletes.Num(); ++Lane)
	{
		AUniteHumanoidActor* Athlete = SpawnedAthletes[Lane];
		if (!Athlete) continue;
		if (LoadedTrajectories.IsValidIndex(Lane) && LoadedTrajectories[Lane].FramesUE.Num() > 0)
		{
			const int32 FrameIdx = (SimTickIndex / 2) % LoadedTrajectories[Lane].FramesUE.Num();
			Athlete->PushSimStepTransforms(SimTime, LoadedTrajectories[Lane].FramesUE[FrameIdx]);
		}
	}
	SimTickIndex++;
}

void AOlympicHeatDirector::ComputeBroadcastCameraPose(
	EBroadcastCameraMode Mode,
	const FVector& FocusCenterUE,
	float TimeSec,
	FVector& OutLocation,
	FRotator& OutRotation)
{
	switch (Mode)
	{
	case EBroadcastCameraMode::WidePack:
		OutLocation = FocusCenterUE + FVector(-950.0, -450.0, 460.0);
		break;
	case EBroadcastCameraMode::TracksideHero:
		OutLocation = FocusCenterUE + FVector(120.0, -340.0, 125.0);
		break;
	case EBroadcastCameraMode::OverheadTactical:
		OutLocation = FocusCenterUE + FVector(-150.0, 0.0, 1150.0);
		break;
	case EBroadcastCameraMode::InstantReplay:
	{
		const float Ang = TimeSec * 0.7f;
		OutLocation = FocusCenterUE + FVector(FMath::Cos(Ang) * 420.0, FMath::Sin(Ang) * 420.0, 210.0);
		break;
	}
	case EBroadcastCameraMode::PodiumOrbit:
	{
		const float Ang = TimeSec * 0.45f;
		OutLocation = FocusCenterUE + FVector(FMath::Cos(Ang) * 520.0, FMath::Sin(Ang) * 520.0, 240.0);
		break;
	}
	case EBroadcastCameraMode::LeaderTrack:
	default:
		OutLocation = FocusCenterUE + FVector(-520.0, -240.0, 260.0);
		break;
	}
	OutRotation = (FocusCenterUE + FVector(0.0, 0.0, 80.0) - OutLocation).Rotation();
}

void AOlympicHeatDirector::UpdateBroadcastCamera(float DeltaSeconds)
{
	if (!BroadcastCamera) return;
	FVector Focus = FVector::ZeroVector;
	int32 Count = 0;
	for (AUniteHumanoidActor* Athlete : SpawnedAthletes)
	{
		if (Athlete)
		{
			Focus += Athlete->GetActorLocation();
			Count++;
		}
	}
	if (Count > 0) Focus /= static_cast<float>(Count);

	FVector TargetLoc;
	FRotator TargetRot;
	ComputeBroadcastCameraPose(CameraMode, Focus, HeatElapsedSec + IdleElapsedSec, TargetLoc, TargetRot);
	const float Blend = FMath::Clamp(DeltaSeconds * 4.5f, 0.0f, 1.0f);
	BroadcastCamera->SetActorLocation(FMath::Lerp(BroadcastCamera->GetActorLocation(), TargetLoc, Blend));
	BroadcastCamera->SetActorRotation(FMath::RInterpTo(BroadcastCamera->GetActorRotation(), TargetRot, DeltaSeconds, 4.5f));
}

void AOlympicHeatDirector::CycleCameraMode()
{
	NotifyUserInput();
	const uint8 Next = (static_cast<uint8>(CameraMode) + 1) % 4; // cycle live modes
	CameraMode = static_cast<EBroadcastCameraMode>(Next);
}

void AOlympicHeatDirector::TriggerInstantReplay()
{
	NotifyUserInput();
	CurrentPhase = EHeatPhase::InstantReplay;
	CameraMode = EBroadcastCameraMode::InstantReplay;
	ReplayCursor01 = 0.0f;
}

void AOlympicHeatDirector::ToggleDebugProxies()
{
	bDebugProxyVisible = !bDebugProxyVisible;
	for (AUniteHumanoidActor* Athlete : SpawnedAthletes)
	{
		if (Athlete) Athlete->SetDebugProxyVisible(bDebugProxyVisible);
	}
}

FString AOlympicHeatDirector::GetCameraModeLabel() const
{
	switch (CameraMode)
	{
	case EBroadcastCameraMode::WidePack:         return TEXT("Wide Pack");
	case EBroadcastCameraMode::TracksideHero:    return TEXT("Trackside Hero");
	case EBroadcastCameraMode::OverheadTactical: return TEXT("Overhead");
	case EBroadcastCameraMode::InstantReplay:    return TEXT("Instant Replay 0.5x");
	case EBroadcastCameraMode::PodiumOrbit:      return TEXT("Podium Orbit");
	default:                                     return TEXT("Leader Track");
	}
}

FString AOlympicHeatDirector::GetPhaseLabel() const
{
	switch (CurrentPhase)
	{
	case EHeatPhase::Countdown:     return TEXT("COUNTDOWN");
	case EHeatPhase::ActiveHeat:    return TEXT("LIVE HEAT");
	case EHeatPhase::InstantReplay: return TEXT("INSTANT REPLAY");
	case EHeatPhase::ResultCard:    return TEXT("RESULTS");
	case EHeatPhase::Podium:        return TEXT("PODIUM CEREMONY");
	default:                        return TEXT("STAGING");
	}
}

void AOlympicHeatDirector::PlayCueByAssetPath(const TCHAR* AssetPath, float Volume)
{
	if (IsRunningCommandlet()) return;
	if (USoundBase* Sound = LoadObject<USoundBase>(nullptr, AssetPath))
	{
		UGameplayStatics::PlaySound2D(GetWorld(), Sound, Volume);
	}
}
