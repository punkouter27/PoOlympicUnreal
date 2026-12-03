#include "OlympicCompetitionSubsystem.h"
#include "PoOlympicUnreal.h"
#include "Kismet/GameplayStatics.h"

static constexpr int32 kPointsTable[8] = { 10, 8, 6, 5, 4, 3, 2, 1 };
static const FString kSaveSlotName = TEXT("PoOlympicUnreal_Save");

void UOlympicCompetitionSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	InitializeDefaults();
}

void UOlympicCompetitionSubsystem::InitializeDefaults()
{
	BuildCatalog();

	// Default 8-lane mixed lineup led by Unitree R1
	Entrants = {
		EUniteCreatureId::UnitreeR1A5,
		EUniteCreatureId::Matt,
		EUniteCreatureId::Zombie,
		EUniteCreatureId::Grandma,
		EUniteCreatureId::Kim,
		EUniteCreatureId::UnitreeR1A5,
		EUniteCreatureId::Kim,
		EUniteCreatureId::Matt
	};
	SeriesPoints.Init(0, kEntrantCount);

	for (EUniteCreatureId Id : { EUniteCreatureId::UnitreeR1A5, EUniteCreatureId::Matt, EUniteCreatureId::Zombie, EUniteCreatureId::Grandma, EUniteCreatureId::Kim })
	{
		AthleteElo.Add(FUniteContractBridge::ToSlug(Id), kInitialElo);
	}
	LoadProgress();
}

void UOlympicCompetitionSubsystem::BuildCatalog()
{
	Events.Reset();
	auto AddEv = [&](int32 Num, const TCHAR* Slug, const TCHAR* Name, const TCHAR* Skill, const TCHAR* Rules,
		bool bHigher, float Dist, float MaxS, float WatchS, float Slope)
	{
		FOlympicEventDef D;
		D.Number = Num;
		D.Slug = Slug;
		D.DisplayName = Name;
		D.Skill = Skill;
		D.Rules = Rules;
		D.bHigherBetter = bHigher;
		D.DistanceM = Dist;
		D.MaxDurationSec = MaxS;
		D.WatchdogSec = WatchS;
		D.SlopeDeg = Slope;
		Events.Add(MoveTemp(D));
	};

	AddEv(1,  TEXT("iron_pedestal"),     TEXT("The Iron Pedestal"),       TEXT("Standing Still"),      TEXT("8 athletes balance on a narrow iron beam under gusts; last standing wins."), true,  0.0f,  20.0f, 30.0f, 0.0f);
	AddEv(5,  TEXT("gust_gauntlet"),     TEXT("The Gust Gauntlet"),       TEXT("Push Shock"),          TEXT("Shaker floor with lateral wind bursts; lowest recovery drift-time wins."),    false, 0.0f,  20.0f, 30.0f, 0.0f);
	AddEv(8,  TEXT("30m_all_fours"),     TEXT("30m All Fours"),           TEXT("Quadruped Crawl"),     TEXT("30m crawl race; standing upright causes DQ."),                                false, 30.0f, 30.0f, 45.0f, 0.0f);
	AddEv(9,  TEXT("inverted_sprint"),   TEXT("The Inverted Sprint"),     TEXT("Backward Walking"),    TEXT("20m reverse sprint; lane drift or backward tumble causes DQ."),               false, 20.0f, 25.0f, 35.0f, 0.0f);
	AddEv(10, TEXT("crab_shuffle"),      TEXT("Crab Shuffle Relay"),      TEXT("Lateral Shuffling"),   TEXT("20m lateral side-step sprint between parallel rails."),                       false, 20.0f, 25.0f, 35.0f, 0.0f);
	AddEv(11, TEXT("slalom_sprint"),     TEXT("Slalom Sprint"),           TEXT("Velocity Vectoring"),  TEXT("Mirror slalom weaving through gates; penalties for missed gates."),           false, 32.0f, 30.0f, 45.0f, 0.0f);
	AddEv(12, TEXT("360_turntable"),     TEXT("The 360 Turntable"),       TEXT("In-Place Yaw Pivot"),  TEXT("3 full 360-degree turns on tight ring spots without neighbor intrusion."),    false, 0.0f,  20.0f, 30.0f, 0.0f);
	AddEv(13, TEXT("steeplechase_jog"),  TEXT("Steeplechase Jog"),        TEXT("Flight Phase Running"),TEXT("50m sprint scored on ground-contact time (finish minus hang time)."),         false, 50.0f, 30.0f, 45.0f, 0.0f);
	AddEv(14, TEXT("alpine_ramp"),       TEXT("The Alpine Ramp"),         TEXT("Mild Incline"),        TEXT("Ascending an 8.0-degree real-Earth stadium ramp into a finish sensor."),      false, 16.0f, 25.0f, 35.0f, 8.0f);
	AddEv(19, TEXT("terminal_velocity"), TEXT("Terminal Velocity Sprint"),TEXT("High-Speed Limit"),    TEXT("Open sprint squeezing inside past break line; ranked by peak speed."),        true,  50.0f, 25.0f, 35.0f, 0.0f);
	AddEv(27, TEXT("resurrection_dash"), TEXT("The Resurrection Dash"),   TEXT("Get-Up from Ground"),  TEXT("Start flat on back; fastest to stand and sprint 5m wins."),                   false, 5.0f,  20.0f, 30.0f, 0.0f);
}

const FOlympicEventDef* UOlympicCompetitionSubsystem::FindEvent(int32 EventNumber) const
{
	return Events.FindByPredicate([EventNumber](const FOlympicEventDef& E) { return E.Number == EventNumber; });
}

void UOlympicCompetitionSubsystem::SetAllEntrants(EUniteCreatureId Creature)
{
	for (int32 i = 0; i < kEntrantCount; ++i) Entrants[i] = Creature;
}

void UOlympicCompetitionSubsystem::SetEntrantSlot(int32 SlotIndex, EUniteCreatureId Creature)
{
	if (Entrants.IsValidIndex(SlotIndex)) Entrants[SlotIndex] = Creature;
}

void UOlympicCompetitionSubsystem::CycleEntrantSlot(int32 SlotIndex)
{
	if (!Entrants.IsValidIndex(SlotIndex)) return;
	const uint8 Next = (static_cast<uint8>(Entrants[SlotIndex]) + 1) % 6;
	Entrants[SlotIndex] = static_cast<EUniteCreatureId>(Next);
}

FString UOlympicCompetitionSubsystem::MakeLaneLabel(EUniteCreatureId Creature, int32 LaneIndex)
{
	if (Creature == EUniteCreatureId::Bye) return TEXT("BYE");
	return FString::Printf(TEXT("%s%d"), *FUniteContractBridge::ToLaneLetter(Creature), LaneIndex + 1);
}

void UOlympicCompetitionSubsystem::BeginSingleEvent(int32 EventNumber)
{
	ActiveMode = EOlympicMode::SingleEvent;
	EventQueue = { EventNumber };
	QueueIndex = 0;
	SeriesPoints.Init(0, kEntrantCount);
}

void UOlympicCompetitionSubsystem::BeginCustomGauntlet(const TArray<int32>& EventNumbers)
{
	if (EventNumbers.Num() == 0) return;
	ActiveMode = EOlympicMode::CustomGauntlet;
	EventQueue = EventNumbers;
	QueueIndex = 0;
	SeriesPoints.Init(0, kEntrantCount);
}

void UOlympicCompetitionSubsystem::BeginRunAllSeries()
{
	ActiveMode = EOlympicMode::RunAllSeries;
	EventQueue.Reset();
	for (const FOlympicEventDef& E : Events) EventQueue.Add(E.Number);
	QueueIndex = 0;
	SeriesPoints.Init(0, kEntrantCount);
}

void UOlympicCompetitionSubsystem::BeginIdleDemo()
{
	ActiveMode = EOlympicMode::IdleDemo;
	EventQueue.Reset();
	for (const FOlympicEventDef& E : Events) EventQueue.Add(E.Number);
	QueueIndex = 0;
	SeriesPoints.Init(0, kEntrantCount);
}

void UOlympicCompetitionSubsystem::ReturnToMenu(bool /*bRecordCurrentHeat*/)
{
	ActiveMode = EOlympicMode::MainMenu;
	EventQueue.Reset();
	QueueIndex = 0;
}

int32 UOlympicCompetitionSubsystem::GetCurrentQueueEventNumber() const
{
	return EventQueue.IsValidIndex(QueueIndex) ? EventQueue[QueueIndex] : -1;
}

TArray<FOlympicLaneResult> UOlympicCompetitionSubsystem::RankHeat(
	int32 EventNumber,
	const TArray<FOlympicLaneResult>& RawResults,
	bool bCompleted,
	bool bWatchdogSkipped) const
{
	const FOlympicEventDef* Ev = FindEvent(EventNumber);
	const bool bHigher = Ev ? Ev->bHigherBetter : false;

	TArray<FOlympicLaneResult> Ordered = RawResults;
	Ordered.Sort([EventNumber, bHigher](const FOlympicLaneResult& A, const FOlympicLaneResult& B)
	{
		auto Tier = [EventNumber, bHigher](const FOlympicLaneResult& R) -> int32
		{
			if (R.CreatureId == EUniteCreatureId::Bye) return 4;
			if (R.bDisqualified) return 3;
			if (EventNumber == 19 && R.bFell) return 2;
			if (!R.bFinished && !bHigher) return 1;
			return 0;
		};
		const int32 TA = Tier(A), TB = Tier(B);
		if (TA != TB) return TA < TB;
		if (TA == 3)
		{
			if (!FMath::IsNearlyEqual(A.SurvivalSec, B.SurvivalSec)) return A.SurvivalSec > B.SurvivalSec;
			return A.Lane < B.Lane;
		}
		if (TA == 1)
		{
			if (!FMath::IsNearlyEqual(A.ProgressM, B.ProgressM)) return A.ProgressM > B.ProgressM;
			return A.Lane < B.Lane;
		}
		if (!FMath::IsNearlyEqual(A.Metric, B.Metric))
		{
			return bHigher ? (A.Metric > B.Metric) : (A.Metric < B.Metric);
		}
		return A.Lane < B.Lane;
	});

	for (int32 i = 0; i < Ordered.Num(); ++i)
	{
		Ordered[i].Place = i + 1;
		if (!bCompleted || bWatchdogSkipped || Ordered[i].CreatureId == EUniteCreatureId::Bye)
		{
			Ordered[i].Points = 0;
		}
		else
		{
			Ordered[i].Points = (i < 8) ? kPointsTable[i] : 0;
		}
	}
	return Ordered;
}

TMap<FString, float> UOlympicCompetitionSubsystem::SubmitHeatOutcome(
	int32 EventNumber,
	const TArray<FOlympicLaneResult>& RawResults,
	bool bCompleted,
	bool bWatchdogSkipped)
{
	TMap<FString, float> Deltas;
	const TArray<FOlympicLaneResult> Ranked = RankHeat(EventNumber, RawResults, bCompleted, bWatchdogSkipped);
	if (!bCompleted || bWatchdogSkipped)
	{
		return Deltas;
	}

	// Accumulate series points
	for (const FOlympicLaneResult& R : Ranked)
	{
		if (SeriesPoints.IsValidIndex(R.Lane))
		{
			SeriesPoints[R.Lane] += R.Points;
		}
	}

	// Pairwise ELO: best placing per distinct athlete, K = 32 / (N - 1), no self-play (PRD §6)
	TMap<FString, int32> BestPlace;
	for (const FOlympicLaneResult& R : Ranked)
	{
		if (R.CreatureId == EUniteCreatureId::Bye) continue;
		const FString Slug = FUniteContractBridge::ToSlug(R.CreatureId);
		if (!BestPlace.Contains(Slug) || R.Place < BestPlace[Slug])
		{
			BestPlace.Add(Slug, R.Place);
		}
	}

	TArray<FString> Athletes;
	BestPlace.GetKeys(Athletes);
	Athletes.Sort();
	const int32 N = Athletes.Num();
	if (N >= 2)
	{
		const float KPair = kEloKBase / static_cast<float>(N - 1);
		TMap<FString, float> OldRatings;
		for (const FString& A : Athletes)
		{
			const float Val = AthleteElo.FindOrAdd(A, kInitialElo);
			OldRatings.Add(A, Val);
			Deltas.Add(A, 0.0f);
		}

		for (int32 i = 0; i < N; ++i)
		{
			for (int32 j = i + 1; j < N; ++j)
			{
				const FString& A = Athletes[i];
				const FString& B = Athletes[j];
				const float EA = 1.0f / (1.0f + FMath::Pow(10.0f, (OldRatings[B] - OldRatings[A]) / 400.0f));
				const float SA = (BestPlace[A] < BestPlace[B]) ? 1.0f : ((BestPlace[A] > BestPlace[B]) ? 0.0f : 0.5f);
				const float D = KPair * (SA - EA);
				Deltas[A] += D;
				Deltas[B] -= D;
			}
		}

		for (const auto& Pair : Deltas)
		{
			AthleteElo.Add(Pair.Key, OldRatings[Pair.Key] + Pair.Value);
		}
	}
	else if (N == 1)
	{
		Deltas.Add(Athletes[0], 0.0f);
	}

	// Update Top-5 World Records
	if (const FOlympicEventDef* Ev = FindEvent(EventNumber))
	{
		FOlympicRecordList& List = EventRecords.FindOrAdd(EventNumber);
		for (const FOlympicLaneResult& R : Ranked)
		{
			if (R.CreatureId == EUniteCreatureId::Bye || R.bDisqualified || !R.bFinished) continue;
			FOlympicRecordEntry Entry;
			Entry.CreatureSlug = FUniteContractBridge::ToSlug(R.CreatureId);
			Entry.LaneLabel = MakeLaneLabel(R.CreatureId, R.Lane);
			Entry.Metric = R.Metric;
			List.Top5.Add(Entry);
		}
		const bool bHigher = Ev->bHigherBetter;
		List.Top5.Sort([bHigher](const FOlympicRecordEntry& A, const FOlympicRecordEntry& B)
		{
			return bHigher ? (A.Metric > B.Metric) : (A.Metric < B.Metric);
		});
		if (List.Top5.Num() > 5) List.Top5.SetNum(5);
	}

	QueueIndex++;
	if (QueueIndex >= EventQueue.Num() && ActiveMode == EOlympicMode::RunAllSeries)
	{
		LastSeriesChampion = FUniteContractBridge::ToSlug(GetSeriesChampion());
	}
	SaveProgress();
	return Deltas;
}

float UOlympicCompetitionSubsystem::GetElo(EUniteCreatureId Creature) const
{
	const float* Found = AthleteElo.Find(FUniteContractBridge::ToSlug(Creature));
	return Found ? *Found : kInitialElo;
}

TArray<FOlympicRecordEntry> UOlympicCompetitionSubsystem::GetTop5Records(int32 EventNumber) const
{
	const FOlympicRecordList* Found = EventRecords.Find(EventNumber);
	return Found ? Found->Top5 : TArray<FOlympicRecordEntry>();
}

int32 UOlympicCompetitionSubsystem::GetSeriesPoints(int32 LaneIndex) const
{
	return SeriesPoints.IsValidIndex(LaneIndex) ? SeriesPoints[LaneIndex] : 0;
}

EUniteCreatureId UOlympicCompetitionSubsystem::GetSeriesChampion() const
{
	int32 BestLane = -1;
	int32 BestPts = -1;
	for (int32 i = 0; i < kEntrantCount; ++i)
	{
		if (Entrants[i] == EUniteCreatureId::Bye) continue;
		if (SeriesPoints[i] > BestPts)
		{
			BestPts = SeriesPoints[i];
			BestLane = i;
		}
	}
	return BestLane >= 0 ? Entrants[BestLane] : EUniteCreatureId::Bye;
}

void UOlympicCompetitionSubsystem::SaveProgress()
{
	if (IsRunningCommandlet()) return;
	UOlympicSaveGame* Save = Cast<UOlympicSaveGame>(UGameplayStatics::CreateSaveGameObject(UOlympicSaveGame::StaticClass()));
	if (!Save) return;
	Save->AthleteElo = AthleteElo;
	Save->EventRecords = EventRecords;
	Save->LastSeriesChampion = LastSeriesChampion;
	UGameplayStatics::SaveGameToSlot(Save, kSaveSlotName, 0);
}

void UOlympicCompetitionSubsystem::LoadProgress()
{
	if (IsRunningCommandlet() || !UGameplayStatics::DoesSaveGameExist(kSaveSlotName, 0)) return;
	if (UOlympicSaveGame* Save = Cast<UOlympicSaveGame>(UGameplayStatics::LoadGameFromSlot(kSaveSlotName, 0)))
	{
		for (const auto& Pair : Save->AthleteElo) AthleteElo.Add(Pair.Key, Pair.Value);
		EventRecords = Save->EventRecords;
		LastSeriesChampion = Save->LastSeriesChampion;
	}
}

void UOlympicCompetitionSubsystem::ResetSave()
{
	for (EUniteCreatureId Id : { EUniteCreatureId::UnitreeR1A5, EUniteCreatureId::Matt, EUniteCreatureId::Zombie, EUniteCreatureId::Grandma, EUniteCreatureId::Kim })
	{
		AthleteElo.Add(FUniteContractBridge::ToSlug(Id), kInitialElo);
	}
	EventRecords.Reset();
	LastSeriesChampion.Empty();
	if (!IsRunningCommandlet())
	{
		UGameplayStatics::DeleteGameInSlot(kSaveSlotName, 0);
	}
}
