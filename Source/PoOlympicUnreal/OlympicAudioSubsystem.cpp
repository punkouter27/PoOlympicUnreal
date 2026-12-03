#include "OlympicAudioSubsystem.h"
#include "PoOlympicUnreal.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

void UOlympicAudioSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	const FString Manifest = FPaths::Combine(FPaths::ProjectDir(), TEXT("data/voices.json"));
	LoadVoiceManifest(Manifest);
}

bool UOlympicAudioSubsystem::LoadVoiceManifest(const FString& ManifestPath)
{
	Profiles.Reset();
	FString Raw;
	if (!FFileHelper::LoadFileToString(Raw, *ManifestPath))
	{
		UE_LOG(LogPoOlympic, Warning, TEXT("Voice manifest not found at %s"), *ManifestPath);
		return false;
	}
	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		return false;
	}
	const TArray<TSharedPtr<FJsonValue>>* Chars = nullptr;
	if (!Root->TryGetArrayField(TEXT("characters"), Chars))
	{
		return false;
	}

	for (const TSharedPtr<FJsonValue>& Val : *Chars)
	{
		const TSharedPtr<FJsonObject> Obj = Val->AsObject();
		if (!Obj.IsValid()) continue;
		FAthleteVoiceProfile Prof;
		Obj->TryGetStringField(TEXT("id"), Prof.CreatureSlug);
		if (const TSharedPtr<FJsonObject>* VoiceObj = nullptr; Obj->TryGetObjectField(TEXT("voice"), VoiceObj) && VoiceObj && VoiceObj->IsValid())
		{
			(*VoiceObj)->TryGetNumberField(TEXT("pitchHz"), Prof.PitchHz);
			(*VoiceObj)->TryGetNumberField(TEXT("formantScale"), Prof.FormantScale);
			(*VoiceObj)->TryGetNumberField(TEXT("breath"), Prof.Breath);
			(*VoiceObj)->TryGetNumberField(TEXT("rasp"), Prof.Rasp);
			(*VoiceObj)->TryGetNumberField(TEXT("tempo"), Prof.Tempo);
			(*VoiceObj)->TryGetStringField(TEXT("timbre"), Prof.Timbre);
		}
		Profiles.Add(Prof.CreatureSlug.ToLower(), Prof);
	}
	UE_LOG(LogPoOlympic, Log, TEXT("Loaded %d athlete voice profiles from %s"), Profiles.Num(), *ManifestPath);
	return Profiles.Num() > 0;
}

const FAthleteVoiceProfile* UOlympicAudioSubsystem::GetVoiceProfile(EUniteCreatureId Creature) const
{
	return Profiles.Find(FUniteContractBridge::ToSlug(Creature).ToLower());
}

FString UOlympicAudioSubsystem::ResolveVoiceLine(EUniteCreatureId Creature, EAthleteEmotion Emotion, int32 Level1To5, int32 Seed) const
{
	const int32 Level = FMath::Clamp(Level1To5, 1, 5);
	const int32 Take = (FMath::Abs(Seed) % 5) + 1;
	static const TCHAR* EmoNames[] = { TEXT("angry"), TEXT("happy"), TEXT("hurt"), TEXT("insult"), TEXT("celebrate") };
	const TCHAR* Emo = EmoNames[FMath::Clamp(static_cast<int32>(Emotion), 0, 4)];
	return FString::Printf(TEXT("procedural:%s:%s:L%d:T%02d"), *FUniteContractBridge::ToSlug(Creature), Emo, Level, Take);
}
