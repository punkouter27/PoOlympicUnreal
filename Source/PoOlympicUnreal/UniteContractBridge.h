#pragma once

#include "CoreMinimal.h"

// Authoritative generated UNITE v3.1 C++ contracts (R6-R14, R26, R34). Never hand-copied.
#include "unite/unitree_r1_a5.gen.h"
#include "unite/kim.gen.h"
#include "unite/grandma.gen.h"
#include "unite/zombie.gen.h"
#include "unite/matt.gen.h"

UENUM(BlueprintType)
enum class EUniteCreatureId : uint8
{
	UnitreeR1A5 UMETA(DisplayName = "UNITREE R1"),
	Matt        UMETA(DisplayName = "MATT"),
	Zombie      UMETA(DisplayName = "ZOMBIE"),
	Grandma     UMETA(DisplayName = "GRANDMA"),
	Kim         UMETA(DisplayName = "KIM"),
	Bye         UMETA(DisplayName = "BYE")
};

struct FUniteSidecarInfo
{
	FString PolicyName;
	FString InterfaceSha256;
	FString MorphologySha256;
	FString PhysicsSha256;
	int32 ContractVersion = 0;
	int32 NObs = 0;
	int32 NAction = 0;
	bool bPortable = false;
};

/**
 * Single authoritative UNITE v3.1 runtime bridge + MuJoCo<->UE5 coordinate conversion (R14, R32, R34).
 * Zero per-tick heap allocations on BuildObs / MapAction paths.
 */
class POOLYMPICUNREAL_API FUniteContractBridge
{
public:
	static constexpr int32 kNObs = UniteContract_unitree_r1_a5::kNObs;
	static constexpr int32 kNAction = UniteContract_unitree_r1_a5::kNAction;
	static constexpr int32 kNRoles = UniteContract_unitree_r1_a5::kNRoles;
	static constexpr float kControlDt = UniteContract_unitree_r1_a5::kControlDt;

	static FString ToSlug(EUniteCreatureId Id);
	static FString ToDisplayName(EUniteCreatureId Id);
	static FString ToLaneLetter(EUniteCreatureId Id);
	static EUniteCreatureId FromSlug(const FString& Slug);

	/** Verify sidecar JSON against pinned UNITE v3.1 hashes (R14, R41). Empty reason = valid. */
	static bool VerifySidecar(
		EUniteCreatureId Id,
		const FUniteSidecarInfo& Sidecar,
		bool bRequirePortable,
		FString& OutReason);

	static bool LoadSidecarJsonFile(const FString& JsonFilePath, FUniteSidecarInfo& OutSidecar, FString& OutError);

	/** Zero-allocation 131-float role observation builder (R6, R8, R34). */
	static void BuildObs(
		EUniteCreatureId Id,
		const float* RoleJointPos,
		const float* RoleJointVel,
		const float* PelvisQuatWxyz,
		const float* PelvisAngVel,
		const float* PrevAction,
		const float* CmdVxVyWz,
		float GaitPhase,
		float* OutObs131) noexcept;

	/** Zero-allocation 28-float role action mapper with soft-limit clipping (R7, R34). */
	static void MapAction(
		EUniteCreatureId Id,
		const float* RawAction28,
		float* OutRoleTargets28) noexcept;

	/**
	 * Single MuJoCo <-> UE5 coordinate conversion function (RULES.md R32, UNREAL-HUMANOID.md §5).
	 * MuJoCo: right-handed, Z-up, metres, quat (w, x, y, z).
	 * UE5:    left-handed,  Z-up, cm,     FQuat (X, Y, Z, W).
	 * Conversion: (x_ue, y_ue, z_ue) = (100*x, -100*y, 100*z); quat (w, x, y, z) -> (w, -x, y, -z).
	 */
	static FVector MjToUEPos(const FVector& MjMetres) noexcept
	{
		return FVector(MjMetres.X * 100.0, -MjMetres.Y * 100.0, MjMetres.Z * 100.0);
	}

	static FVector UEToMjPos(const FVector& UECm) noexcept
	{
		return FVector(UECm.X * 0.01, -UECm.Y * 0.01, UECm.Z * 0.01);
	}

	static FQuat MjToUEQuat(double W, double X, double Y, double Z) noexcept
	{
		FQuat Q(-X, Y, -Z, W);
		Q.Normalize();
		return Q;
	}

	static void UEToMjQuat(const FQuat& Q, double& OutW, double& OutX, double& OutY, double& OutZ) noexcept
	{
		FQuat N = Q.GetNormalized();
		OutW = N.W;
		OutX = -N.X;
		OutY = N.Y;
		OutZ = -N.Z;
	}

	static FTransform MjToUETransform(const FVector& MjPos, double W, double X, double Y, double Z) noexcept
	{
		return FTransform(MjToUEQuat(W, X, Y, Z), MjToUEPos(MjPos), FVector::OneVector);
	}
};
