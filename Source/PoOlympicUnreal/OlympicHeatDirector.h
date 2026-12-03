#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "UniteContractBridge.h"
#include "UniteHumanoidActor.h"
#include "OlympicHeatDirector.generated.h"

class ACameraActor;
class USoundBase;

UENUM(BlueprintType)
enum class EBroadcastCameraMode : uint8
{
	LeaderTrack      UMETA(DisplayName = "Leader Track"),
	WidePack         UMETA(DisplayName = "Wide Stadium Pack"),
	TracksideHero    UMETA(DisplayName = "Trackside Hero"),
	OverheadTactical UMETA(DisplayName = "Overhead Tactical"),
	InstantReplay    UMETA(DisplayName = "Instant Replay (0.5x)"),
	PodiumOrbit      UMETA(DisplayName = "Podium Orbit")
};

UENUM(BlueprintType)
enum class EHeatPhase : uint8
{
	Staging,
	Countdown,
	ActiveHeat,
	InstantReplay,
	ResultCard,
	Podium
};

/**
 * Live 50 Hz heat director, 8-lane UNITE athlete spawner, Broadcast Camera Director,
 * Instant Replay controller, and spatial audio cue trigger (Slices 5-6).
 */
UCLASS()
class POOLYMPICUNREAL_API AOlympicHeatDirector : public AActor
{
	GENERATED_BODY()

public:
	AOlympicHeatDirector();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "PoOlympic")
	int32 EventNumber = 1;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "PoOlympic")
	bool bIsMainMenuMap = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "PoOlympic")
	bool bIsPodiumMap = false;

	UPROPERTY(BlueprintReadOnly, Category = "PoOlympic")
	EHeatPhase CurrentPhase = EHeatPhase::Staging;

	UPROPERTY(BlueprintReadOnly, Category = "PoOlympic")
	EBroadcastCameraMode CameraMode = EBroadcastCameraMode::LeaderTrack;

	UPROPERTY(BlueprintReadOnly, Category = "PoOlympic")
	float HeatElapsedSec = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category = "PoOlympic")
	float IdleElapsedSec = 0.0f;

	void CycleCameraMode();
	void TriggerInstantReplay();
	void ToggleDebugProxies();
	void NotifyUserInput() { IdleElapsedSec = 0.0f; }

	FString GetCameraModeLabel() const;
	FString GetPhaseLabel() const;
	const TArray<TObjectPtr<AUniteHumanoidActor>>& GetSpawnedAthletes() const { return SpawnedAthletes; }

	/** Computes smooth broadcast camera location & rotation for a given mode (unit-tested). */
	static void ComputeBroadcastCameraPose(
		EBroadcastCameraMode Mode,
		const FVector& FocusCenterUE,
		float TimeSec,
		FVector& OutLocation,
		FRotator& OutRotation);

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void SpawnLineupAthletes();
	void LoadReplayTrajectoryIfPresent();
	void StepFixed50Hz();
	void UpdateBroadcastCamera(float DeltaSeconds);
	void PlayCueByAssetPath(const TCHAR* AssetPath, float Volume = 0.8f);

	struct FLaneTrajectory
	{
		TArray<TArray<FTransform>> FramesUE; // [frame][body]
	};

	UPROPERTY()
	TArray<TObjectPtr<AUniteHumanoidActor>> SpawnedAthletes;

	UPROPERTY()
	TArray<FVector> LaneAnchorLocations;

	UPROPERTY()
	TObjectPtr<ACameraActor> BroadcastCamera;

	TArray<FLaneTrajectory> LoadedTrajectories;
	double SimAccumulatorSec = 0.0;
	int32 SimTickIndex = 0;
	float ReplayCursor01 = 0.0f;
	float ResultPauseElapsed = 0.0f;
	bool bDebugProxyVisible = false;
};
