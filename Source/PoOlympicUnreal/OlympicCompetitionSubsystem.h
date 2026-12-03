#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "UniteContractBridge.h"
#include "OlympicCompetitionSubsystem.generated.h"

USTRUCT(BlueprintType)
struct FOlympicEventDef
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) int32 Number = 1;
	UPROPERTY(BlueprintReadOnly) FString Slug;
	UPROPERTY(BlueprintReadOnly) FString DisplayName;
	UPROPERTY(BlueprintReadOnly) FString Skill;
	UPROPERTY(BlueprintReadOnly) FString Rules;
	UPROPERTY(BlueprintReadOnly) bool bHigherBetter = false;
	UPROPERTY(BlueprintReadOnly) float DistanceM = 0.0f;
	UPROPERTY(BlueprintReadOnly) float MaxDurationSec = 20.0f;
	UPROPERTY(BlueprintReadOnly) float WatchdogSec = 30.0f;
	UPROPERTY(BlueprintReadOnly) float SlopeDeg = 0.0f;
};

USTRUCT(BlueprintType)
struct FOlympicLaneResult
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) int32 Lane = 0;
	UPROPERTY(BlueprintReadOnly) EUniteCreatureId CreatureId = EUniteCreatureId::Bye;
	UPROPERTY(BlueprintReadOnly) bool bFinished = false;
	UPROPERTY(BlueprintReadOnly) bool bDisqualified = false;
	UPROPERTY(BlueprintReadOnly) bool bFell = false;
	UPROPERTY(BlueprintReadOnly) float Metric = 0.0f;
	UPROPERTY(BlueprintReadOnly) float ProgressM = 0.0f;
	UPROPERTY(BlueprintReadOnly) float SurvivalSec = 0.0f;
	UPROPERTY(BlueprintReadOnly) int32 Place = 0;
	UPROPERTY(BlueprintReadOnly) int32 Points = 0;
};

USTRUCT(BlueprintType)
struct FOlympicRecordEntry
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) FString CreatureSlug;
	UPROPERTY(BlueprintReadOnly) FString LaneLabel;
	UPROPERTY(BlueprintReadOnly) float Metric = 0.0f;
};

USTRUCT()
struct FOlympicRecordList
{
	GENERATED_BODY()

	UPROPERTY() TArray<FOlympicRecordEntry> Top5;
};

UCLASS()
class POOLYMPICUNREAL_API UOlympicSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY() TMap<FString, float> AthleteElo;
	UPROPERTY() TMap<int32, FOlympicRecordList> EventRecords;
	UPROPERTY() FString LastSeriesChampion;
	UPROPERTY() float IdleDemoSeconds = 30.0f;
};

UENUM(BlueprintType)
enum class EOlympicMode : uint8
{
	MainMenu,
	SingleEvent,
	CustomGauntlet,
	RunAllSeries,
	IdleDemo
};

/**
 * Authoritative UE5 tournament, ELO (K=32, base 1000), Top-5 Records, 11-Event Catalog,
 * 8-Lane Lineup, 30s Idle Demo Mode & Watchdog subsystem (mirrors tools/olympicsim/rules.py).
 */
UCLASS()
class POOLYMPICUNREAL_API UOlympicCompetitionSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static constexpr int32 kEntrantCount = 8;
	static constexpr float kInitialElo = 1000.0f;
	static constexpr float kEloKBase = 32.0f;
	static constexpr float kResultPauseSec = 4.5f;
	static constexpr float kDefaultIdleDemoSec = 30.0f;

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	void InitializeDefaults();

	const TArray<FOlympicEventDef>& GetPlayableEvents() const { return Events; }
	const FOlympicEventDef* FindEvent(int32 EventNumber) const;

	// Lineup (8 slots; BYE spawns no athlete)
	void SetAllEntrants(EUniteCreatureId Creature);
	void SetEntrantSlot(int32 SlotIndex, EUniteCreatureId Creature);
	void CycleEntrantSlot(int32 SlotIndex);
	const TArray<EUniteCreatureId>& GetEntrants() const { return Entrants; }
	static FString MakeLaneLabel(EUniteCreatureId Creature, int32 LaneIndex);

	// Competition execution
	void BeginSingleEvent(int32 EventNumber);
	void BeginCustomGauntlet(const TArray<int32>& EventNumbers);
	void BeginRunAllSeries();
	void BeginIdleDemo();
	void ReturnToMenu(bool bRecordCurrentHeat);

	// Judging, ELO & Records
	TArray<FOlympicLaneResult> RankHeat(
		int32 EventNumber,
		const TArray<FOlympicLaneResult>& RawResults,
		bool bCompleted,
		bool bWatchdogSkipped) const;

	TMap<FString, float> SubmitHeatOutcome(
		int32 EventNumber,
		const TArray<FOlympicLaneResult>& RawResults,
		bool bCompleted,
		bool bWatchdogSkipped);

	float GetElo(EUniteCreatureId Creature) const;
	TArray<FOlympicRecordEntry> GetTop5Records(int32 EventNumber) const;
	int32 GetSeriesPoints(int32 LaneIndex) const;
	EUniteCreatureId GetSeriesChampion() const;

	EOlympicMode GetMode() const { return ActiveMode; }
	int32 GetCurrentQueueEventNumber() const;
	const FString& GetLastPolicyStatus() const { return LastPolicyStatus; }
	void SetLastPolicyStatus(const FString& Status) { LastPolicyStatus = Status; }

	void SaveProgress();
	void ResetSave();

private:
	void BuildCatalog();
	void LoadProgress();

	TArray<FOlympicEventDef> Events;
	TArray<EUniteCreatureId> Entrants;
	TArray<int32> EventQueue;
	int32 QueueIndex = 0;
	EOlympicMode ActiveMode = EOlympicMode::MainMenu;
	TArray<int32> SeriesPoints;
	TMap<FString, float> AthleteElo;
	TMap<int32, FOlympicRecordList> EventRecords;
	FString LastSeriesChampion;
	FString LastPolicyStatus = TEXT("UNITE v3.1 ready");
};
