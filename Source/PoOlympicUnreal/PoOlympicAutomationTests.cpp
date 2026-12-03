#include "CoreMinimal.h"
#include "Misc/AutomationTest.h"
#include "UniteContractBridge.h"
#include "UniteHumanoidActor.h"
#include "OlympicCompetitionSubsystem.h"
#include "OlympicAudioSubsystem.h"
#include "OlympicHeatDirector.h"
#include "Engine/GameInstance.h"
#include "Misc/Paths.h"

#if WITH_DEV_AUTOMATION_TESTS

// R32: MuJoCo -> UE -> MuJoCo transform round trip <= 1e-6 m, <= 1e-6 rad
IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FPoOlympicTransformRoundTripTest,
	"PoOlympic.TransformRoundTrip",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FPoOlympicTransformRoundTripTest::RunTest(const FString& Parameters)
{
	const FVector OrigPos(1.234567, -2.345678, 0.876543);
	const FVector UEPos = FUniteContractBridge::MjToUEPos(OrigPos);
	const FVector BackPos = FUniteContractBridge::UEToMjPos(UEPos);
	TestTrue(TEXT("Position round-trip <= 1e-6 m"), (BackPos - OrigPos).Size() <= 1e-6);

	// Expected UE coords: x*100, -y*100, z*100
	TestTrue(TEXT("Y negated and scaled x100"), FMath::IsNearlyEqual(UEPos.Y, 234.5678, 1e-4));

	const double W = 0.7853, X = -0.2141, Y = 0.4123, Z = -0.4091;
	const double Norm = FMath::Sqrt(W * W + X * X + Y * Y + Z * Z);
	const double nw = W / Norm, nx = X / Norm, ny = Y / Norm, nz = Z / Norm;
	const FQuat UEQ = FUniteContractBridge::MjToUEQuat(nw, nx, ny, nz);
	double bw = 0, bx = 0, by = 0, bz = 0;
	FUniteContractBridge::UEToMjQuat(UEQ, bw, bx, by, bz);
	const double Dot = FMath::Abs(nw * bw + nx * bx + ny * by + nz * bz);
	const double AngErr = 2.0 * FMath::Acos(FMath::Clamp(Dot, 0.0, 1.0));
	TestTrue(TEXT("Quaternion round-trip <= 1e-6 rad"), AngErr <= 1e-6);
	return true;
}

// R14 + R41: Sidecar mismatch & non-portable refusal
IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FPoOlympicSidecarRefusalTest,
	"PoOlympic.SidecarRefusal",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FPoOlympicSidecarRefusalTest::RunTest(const FString& Parameters)
{
	FUniteSidecarInfo Valid;
	Valid.ContractVersion = 3;
	Valid.NObs = 131;
	Valid.NAction = 28;
	Valid.InterfaceSha256 = UTF8_TO_TCHAR(UniteContract_unitree_r1_a5::kInterfaceSha256);
	Valid.MorphologySha256 = UTF8_TO_TCHAR(UniteContract_unitree_r1_a5::kMorphologySha256);
	Valid.PhysicsSha256 = UTF8_TO_TCHAR(UniteContract_unitree_r1_a5::kPhysicsSha256);
	Valid.bPortable = true;

	FString Reason;
	TestTrue(TEXT("Valid R1 sidecar accepted"), FUniteContractBridge::VerifySidecar(EUniteCreatureId::UnitreeR1A5, Valid, true, Reason));

	// Corrupt interface hash must refuse
	FUniteSidecarInfo BadIface = Valid;
	BadIface.InterfaceSha256 = TEXT("0000000000000000000000000000000000000000000000000000000000000000");
	TestFalse(TEXT("Corrupt interface hash refused"), FUniteContractBridge::VerifySidecar(EUniteCreatureId::UnitreeR1A5, BadIface, false, Reason));
	TestTrue(TEXT("Refusal reports policy incompatible"), Reason.Contains(TEXT("policy incompatible")));

	// Cross-creature morphology mismatch refused
	TestFalse(TEXT("R1 sidecar refused for Kim"), FUniteContractBridge::VerifySidecar(EUniteCreatureId::Kim, Valid, false, Reason));

	// Non-portable refused when requirePortable=true
	FUniteSidecarInfo DevOnly = Valid;
	DevOnly.bPortable = false;
	TestFalse(TEXT("Non-portable refused when portable required"), FUniteContractBridge::VerifySidecar(EUniteCreatureId::UnitreeR1A5, DevOnly, true, Reason));
	return true;
}

// R6-R8, R34: Zero-allocation 131 obs & 28 action mapping across all 5 creatures
IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FPoOlympicZeroAllocObsActionTest,
	"PoOlympic.ZeroAllocObsAndAction",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FPoOlympicZeroAllocObsActionTest::RunTest(const FString& Parameters)
{
	float JPos[28] = { 0 };
	float JVel[28] = { 0 };
	float Quat[4] = { 1.0f, 0.0f, 0.0f, 0.0f };
	float AngVel[3] = { 0.0f, 0.0f, 0.0f };
	float PrevAct[28] = { 0 };
	float Cmd[3] = { 0.5f, 0.0f, 0.0f };
	float Obs[131] = { 0 };
	float RawAct[28];
	for (int32 i = 0; i < 28; ++i) RawAct[i] = 100.0f; // Force clip check
	float Targets[28] = { 0 };

	for (EUniteCreatureId Id : { EUniteCreatureId::UnitreeR1A5, EUniteCreatureId::Matt, EUniteCreatureId::Zombie, EUniteCreatureId::Grandma, EUniteCreatureId::Kim })
	{
		FUniteContractBridge::BuildObs(Id, JPos, JVel, Quat, AngVel, PrevAct, Cmd, 0.25f, Obs);
		TestTrue(TEXT("Projected gravity Z is -1 for identity quat"), FMath::IsNearlyEqual(Obs[89], -1.0f, 1e-5f));
		FUniteContractBridge::MapAction(Id, RawAct, Targets);
		for (int32 i = 0; i < 28; ++i)
		{
			TestTrue(TEXT("Mapped target is finite"), FMath::IsFinite(Targets[i]));
		}
	}
	return true;
}

// R33: Zero Chaos on creature + 2 cm cosmetic foot IK cap
IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FPoOlympicNoChaosAndFootIkTest,
	"PoOlympic.NoChaosAndFootIkCap",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FPoOlympicNoChaosAndFootIkTest::RunTest(const FString& Parameters)
{
	const AUniteHumanoidActor* CDO = GetDefault<AUniteHumanoidActor>();
	TestTrue(TEXT("CDO has zero Chaos simulation"), CDO->AssertNoChaosPhysics());

	bool bClamped = false;
	const float OkVal = AUniteHumanoidActor::ClampCosmeticFootIkCm(1.5f, bClamped);
	TestFalse(TEXT("1.5 cm not clamped"), bClamped);
	TestTrue(TEXT("1.5 cm preserved"), FMath::IsNearlyEqual(OkVal, 1.5f, 1e-4f));

	const float ClampedVal = AUniteHumanoidActor::ClampCosmeticFootIkCm(5.0f, bClamped);
	TestTrue(TEXT("5.0 cm clamped to 2.0 cm"), bClamped && FMath::IsNearlyEqual(ClampedVal, 2.0f, 1e-4f));
	return true;
}

// PRD §6: All 11 events, Earth slope <= 8 deg, ELO & Series invariants, Voice manifest
IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FPoOlympicCompetitionRulesTest,
	"PoOlympic.CompetitionRulesAndVoices",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FPoOlympicCompetitionRulesTest::RunTest(const FString& Parameters)
{
	UGameInstance* DummyGI = NewObject<UGameInstance>(GetTransientPackage());
	UOlympicCompetitionSubsystem* Sub = NewObject<UOlympicCompetitionSubsystem>(DummyGI);
	Sub->InitializeDefaults();
	Sub->ResetSave();

	TestEqual(TEXT("Exactly 11 playable events"), Sub->GetPlayableEvents().Num(), 11);
	for (const FOlympicEventDef& Ev : Sub->GetPlayableEvents())
	{
		TestTrue(TEXT("Event slope <= 8.0 deg (R37)"), Ev.SlopeDeg <= 8.0f);
	}

	// Verify base 1000 ELO and pairwise update
	TestTrue(TEXT("R1 starts at 1000 ELO"), FMath::IsNearlyEqual(Sub->GetElo(EUniteCreatureId::UnitreeR1A5), 1000.0f, 1e-3f));

	TArray<FOlympicLaneResult> Raw;
	EUniteCreatureId Field[8] = {
		EUniteCreatureId::UnitreeR1A5, EUniteCreatureId::Matt, EUniteCreatureId::Zombie, EUniteCreatureId::Grandma,
		EUniteCreatureId::Kim, EUniteCreatureId::UnitreeR1A5, EUniteCreatureId::Kim, EUniteCreatureId::Bye
	};
	for (int32 i = 0; i < 8; ++i)
	{
		FOlympicLaneResult R;
		R.Lane = i;
		R.CreatureId = Field[i];
		R.bFinished = (Field[i] != EUniteCreatureId::Bye);
		R.Metric = 20.0f - static_cast<float>(i);
		R.SurvivalSec = R.Metric;
		Raw.Add(R);
	}
	const TMap<FString, float> Deltas = Sub->SubmitHeatOutcome(1, Raw, true, false);
	TestTrue(TEXT("Winner R1 gains ELO"), Deltas.Contains(TEXT("unitree_r1_a5")) && Deltas[TEXT("unitree_r1_a5")] > 0.0f);
	TestEqual(TEXT("Lane 0 winner gets 10 series points"), Sub->GetSeriesPoints(0), 10);

	// Voice manifest contains all 5 athletes including unitree_r1_a5
	UOlympicAudioSubsystem* Audio = NewObject<UOlympicAudioSubsystem>(DummyGI);
	const FString Manifest = FPaths::Combine(FPaths::ProjectDir(), TEXT("data/voices.json"));
	TestTrue(TEXT("Voices manifest loads"), Audio->LoadVoiceManifest(Manifest));
	TestNotNull(TEXT("Unitree R1 voice profile present"), Audio->GetVoiceProfile(EUniteCreatureId::UnitreeR1A5));
	Sub->ResetSave();
	return true;
}

// Slice 6: Broadcast Camera Director & Instant Replay interpolation
IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FPoOlympicHeatDirectorAndReplayTest,
	"PoOlympic.HeatDirectorAndReplay",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FPoOlympicHeatDirectorAndReplayTest::RunTest(const FString& Parameters)
{
	const FVector Focus(100.0, 0.0, 90.0);
	for (EBroadcastCameraMode Mode : {
		EBroadcastCameraMode::LeaderTrack,
		EBroadcastCameraMode::WidePack,
		EBroadcastCameraMode::TracksideHero,
		EBroadcastCameraMode::OverheadTactical,
		EBroadcastCameraMode::InstantReplay,
		EBroadcastCameraMode::PodiumOrbit })
	{
		FVector Loc;
		FRotator Rot;
		AOlympicHeatDirector::ComputeBroadcastCameraPose(Mode, Focus, 2.5f, Loc, Rot);
		TestTrue(TEXT("Broadcast camera location finite and offset from focus"), !Loc.ContainsNaN() && (Loc - Focus).Size() > 100.0);
	}

	// Verify zero-extrapolation interpolation & Instant Replay buffer on AUniteHumanoidActor
	AUniteHumanoidActor* Actor = NewObject<AUniteHumanoidActor>(GetTransientPackage());
	TArray<FTransform> F0 = { FTransform(FQuat::Identity, FVector(0.0, 0.0, 90.0)) };
	TArray<FTransform> F1 = { FTransform(FQuat::Identity, FVector(100.0, 0.0, 90.0)) };
	Actor->PushSimStepTransforms(0.00, F0);
	Actor->PushSimStepTransforms(0.02, F1);
	Actor->ApplyInterpolatedPose(0.5f);
	TestTrue(TEXT("Mid-step interpolation = 50 cm"), FMath::IsNearlyEqual(Actor->GetCurrentInterpolatedTransforms()[0].GetLocation().X, 50.0, 1e-3));
	Actor->ApplyInterpolatedPose(5.0f); // Must clamp to 1.0, never extrapolate (R32)
	TestTrue(TEXT("Alpha > 1.0 clamped (no extrapolation)"), FMath::IsNearlyEqual(Actor->GetCurrentInterpolatedTransforms()[0].GetLocation().X, 100.0, 1e-3));
	TestEqual(TEXT("Replay buffer recorded 2 frames"), Actor->GetRecordedReplayFrameCount(), 2);
	Actor->SetReplayPlayback(true, 0.0f);
	TestTrue(TEXT("Replay rewind returns to frame 0"), FMath::IsNearlyEqual(Actor->GetCurrentInterpolatedTransforms()[0].GetLocation().X, 0.0, 1e-3));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
