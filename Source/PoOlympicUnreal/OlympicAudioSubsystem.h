#pragma once

#include "CoreMinimal.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "UniteContractBridge.h"
#include "OlympicAudioSubsystem.generated.h"

UENUM(BlueprintType)
enum class EAthleteEmotion : uint8
{
	Angry,
	Happy,
	Hurt,
	Insult,
	Celebrate
};

USTRUCT(BlueprintType)
struct FAthleteVoiceProfile
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly) FString CreatureSlug;
	UPROPERTY(BlueprintReadOnly) float PitchHz = 140.0f;
	UPROPERTY(BlueprintReadOnly) float FormantScale = 1.0f;
	UPROPERTY(BlueprintReadOnly) float Breath = 0.08f;
	UPROPERTY(BlueprintReadOnly) float Rasp = 0.14f;
	UPROPERTY(BlueprintReadOnly) float Tempo = 1.0f;
	UPROPERTY(BlueprintReadOnly) FString Timbre = TEXT("adult-male");
	UPROPERTY(BlueprintReadOnly) int32 RecordedClipCount = 0;
};

/**
 * Spatial stadium audio & 5-emotion x 5-level athlete voice manager (PRD §4.2, §6).
 * Reads `data/voices.json`, uses genuine recorded WAVs when `exists=true`,
 * and falls back cleanly to deterministic procedural formant/robotic synthesis (including Unitree R1).
 */
UCLASS()
class POOLYMPICUNREAL_API UOlympicAudioSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	bool LoadVoiceManifest(const FString& ManifestPath);
	const FAthleteVoiceProfile* GetVoiceProfile(EUniteCreatureId Creature) const;

	/** Resolves either a verified recorded WAV path or "procedural:<slug>:<emotion>:L<level>" */
	FString ResolveVoiceLine(EUniteCreatureId Creature, EAthleteEmotion Emotion, int32 Level1To5, int32 Seed) const;

private:
	TMap<FString, FAthleteVoiceProfile> Profiles;
};
