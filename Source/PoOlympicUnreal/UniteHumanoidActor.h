#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "UniteContractBridge.h"
#include "UniteHumanoidActor.generated.h"

class USkeletalMeshComponent;

USTRUCT()
struct FUniteReplayFrame
{
	GENERATED_BODY()

	double SimTimeSec = 0.0;
	TArray<FTransform> BodyWorldTransforms;
};

/**
 * UNITE R29-R34 three-mesh humanoid render actor:
 *   MuJoCo 50 Hz xpos/xquat -> ProxyMesh (SK_<id>_Proxy, exact world copy, no IK)
 *                           -> DisplayMesh (RTG_<id>_to_Mannequin / skin.glb, cosmetic foot IK <= 2 cm)
 * Zero Chaos physics on creature; fixed-step sim + interpolated render (no extrapolation); 15s Instant Replay ring buffer.
 */
UCLASS()
class POOLYMPICUNREAL_API AUniteHumanoidActor : public AActor
{
	GENERATED_BODY()

public:
	AUniteHumanoidActor();

	static constexpr float kMaxCosmeticFootIkCm = 2.0f;
	static constexpr int32 kReplayCapacityFrames = 750; // 15 s at 50 Hz

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "UNITE")
	EUniteCreatureId CreatureId = EUniteCreatureId::UnitreeR1A5;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "UNITE")
	int32 LaneIndex = 0;

	/** Sim proxy skeletal mesh (SK_<id>_Proxy): exact world transforms, no IK, togglable debug view (R29). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "UNITE|Render")
	TObjectPtr<USkeletalMeshComponent> ProxyMesh;

	/** Display skeletal mesh retargeted from ProxyMesh (R29-R31). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "UNITE|Render")
	TObjectPtr<USkeletalMeshComponent> DisplayMesh;

	/** Push one 50 Hz MuJoCo step of body transforms (converted via FUniteContractBridge::MjToUETransform). */
	void PushSimStepTransforms(double SimTimeSec, const TArray<FTransform>& BodyTransformsUE);

	/** Render-frame interpolation strictly in [0, 1] (zero extrapolation, R32). */
	void ApplyInterpolatedPose(float Alpha);

	/** Clamp cosmetic foot IK correction to <= 2.0 cm (R33). */
	static float ClampCosmeticFootIkCm(float RawOffsetCm, bool& bOutWasClamped);

	/** Verify zero Chaos physics on both meshes (R33 automation check). */
	bool AssertNoChaosPhysics() const;

	void SetDebugProxyVisible(bool bVisible);
	void SetReplayPlayback(bool bReplay, float NormalizedTime);

	const TArray<FTransform>& GetCurrentInterpolatedTransforms() const { return InterpolatedBodies; }
	int32 GetRecordedReplayFrameCount() const { return ReplayBuffer.Num(); }

protected:
	virtual void BeginPlay() override;

private:
	void EnforceZeroChaos();

	TArray<FTransform> PrevBodies;
	TArray<FTransform> CurrBodies;
	TArray<FTransform> InterpolatedBodies;
	TArray<FUniteReplayFrame> ReplayBuffer;
	int32 ReplayWriteCursor = 0;
	bool bReplayWrapped = false;
};
