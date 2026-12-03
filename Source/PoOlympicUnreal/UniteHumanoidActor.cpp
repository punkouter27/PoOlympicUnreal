#include "UniteHumanoidActor.h"
#include "PoOlympicUnreal.h"
#include "Components/SkeletalMeshComponent.h"

AUniteHumanoidActor::AUniteHumanoidActor()
{
	PrimaryActorTick.bCanEverTick = false;

	ProxyMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("ProxyMesh"));
	RootComponent = ProxyMesh;
	ProxyMesh->SetVisibility(false, false); // Hidden by default; toggled via /diag (R29)
	ProxyMesh->bEnableUpdateRateOptimizations = false; // R34: URO off for hero creatures

	DisplayMesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("DisplayMesh"));
	DisplayMesh->SetupAttachment(ProxyMesh);
	DisplayMesh->bEnableUpdateRateOptimizations = false;

	EnforceZeroChaos();
}

void AUniteHumanoidActor::BeginPlay()
{
	Super::BeginPlay();
	EnforceZeroChaos();
}

void AUniteHumanoidActor::EnforceZeroChaos()
{
	auto ConfigureQueryOnly = [](USkeletalMeshComponent* Comp)
	{
		if (!Comp) return;
		Comp->SetSimulatePhysics(false);
		Comp->SetEnableGravity(false);
		Comp->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	};
	ConfigureQueryOnly(ProxyMesh);
	ConfigureQueryOnly(DisplayMesh);
}

bool AUniteHumanoidActor::AssertNoChaosPhysics() const
{
	const bool bProxyOff = ProxyMesh && !ProxyMesh->IsSimulatingPhysics();
	const bool bDisplayOff = DisplayMesh && !DisplayMesh->IsSimulatingPhysics();
	return bProxyOff && bDisplayOff;
}

void AUniteHumanoidActor::PushSimStepTransforms(double SimTimeSec, const TArray<FTransform>& BodyTransformsUE)
{
	if (CurrBodies.Num() == BodyTransformsUE.Num())
	{
		PrevBodies = CurrBodies;
	}
	else
	{
		PrevBodies = BodyTransformsUE;
	}
	CurrBodies = BodyTransformsUE;

	if (CurrBodies.Num() > 0)
	{
		// Actor root follows MuJoCo pelvis; CMC never moves the creature (R33)
		SetActorLocation(CurrBodies[0].GetLocation());
	}

	// Ring-buffer Instant Replay recording
	if (ReplayBuffer.Num() < kReplayCapacityFrames)
	{
		FUniteReplayFrame Frame;
		Frame.SimTimeSec = SimTimeSec;
		Frame.BodyWorldTransforms = BodyTransformsUE;
		ReplayBuffer.Add(MoveTemp(Frame));
		ReplayWriteCursor = ReplayBuffer.Num() % kReplayCapacityFrames;
	}
	else
	{
		ReplayBuffer[ReplayWriteCursor].SimTimeSec = SimTimeSec;
		ReplayBuffer[ReplayWriteCursor].BodyWorldTransforms = BodyTransformsUE;
		ReplayWriteCursor = (ReplayWriteCursor + 1) % kReplayCapacityFrames;
		bReplayWrapped = true;
	}
}

void AUniteHumanoidActor::ApplyInterpolatedPose(float Alpha)
{
	const float Clamped = FMath::Clamp(Alpha, 0.0f, 1.0f); // R32: never extrapolate
	const int32 Count = CurrBodies.Num();
	if (Count == 0)
	{
		return;
	}
	InterpolatedBodies.SetNum(Count, EAllowShrinking::No);
	for (int32 i = 0; i < Count; ++i)
	{
		const FTransform& A = (i < PrevBodies.Num()) ? PrevBodies[i] : CurrBodies[i];
		const FTransform& B = CurrBodies[i];
		InterpolatedBodies[i].SetLocation(FMath::Lerp(A.GetLocation(), B.GetLocation(), Clamped));
		InterpolatedBodies[i].SetRotation(FQuat::Slerp(A.GetRotation(), B.GetRotation(), Clamped));
		InterpolatedBodies[i].SetScale3D(FVector::OneVector);
	}
}

float AUniteHumanoidActor::ClampCosmeticFootIkCm(float RawOffsetCm, bool& bOutWasClamped)
{
	const float Clamped = FMath::Clamp(RawOffsetCm, -kMaxCosmeticFootIkCm, kMaxCosmeticFootIkCm);
	bOutWasClamped = !FMath::IsNearlyEqual(Clamped, RawOffsetCm, 1e-4f);
	if (bOutWasClamped)
	{
		UE_LOG(LogPoOlympic, Warning, TEXT("[UNITE R33] Cosmetic foot IK %.2f cm exceeded 2 cm cap; clamped to %.2f cm"),
			RawOffsetCm, Clamped);
	}
	return Clamped;
}

void AUniteHumanoidActor::SetDebugProxyVisible(bool bVisible)
{
	if (ProxyMesh)
	{
		ProxyMesh->SetVisibility(bVisible, false);
	}
}

void AUniteHumanoidActor::SetReplayPlayback(bool bReplay, float NormalizedTime)
{
	if (!bReplay || ReplayBuffer.Num() == 0)
	{
		return;
	}
	const int32 Total = ReplayBuffer.Num();
	const int32 StartIdx = bReplayWrapped ? ReplayWriteCursor : 0;
	const int32 Offset = FMath::Clamp(FMath::RoundToInt(NormalizedTime * static_cast<float>(Total - 1)), 0, Total - 1);
	const int32 Idx = (StartIdx + Offset) % Total;
	InterpolatedBodies = ReplayBuffer[Idx].BodyWorldTransforms;
	if (InterpolatedBodies.Num() > 0)
	{
		SetActorLocation(InterpolatedBodies[0].GetLocation());
	}
}
