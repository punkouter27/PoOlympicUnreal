#include "UniteContractBridge.h"
#include "PoOlympicUnreal.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

FString FUniteContractBridge::ToSlug(EUniteCreatureId Id)
{
	switch (Id)
	{
	case EUniteCreatureId::UnitreeR1A5: return TEXT("unitree_r1_a5");
	case EUniteCreatureId::Matt:        return TEXT("matt");
	case EUniteCreatureId::Zombie:      return TEXT("zombie");
	case EUniteCreatureId::Grandma:     return TEXT("grandma");
	case EUniteCreatureId::Kim:         return TEXT("kim");
	default:                            return TEXT("BYE");
	}
}

FString FUniteContractBridge::ToDisplayName(EUniteCreatureId Id)
{
	switch (Id)
	{
	case EUniteCreatureId::UnitreeR1A5: return TEXT("UNITREE R1");
	case EUniteCreatureId::Matt:        return TEXT("MATT");
	case EUniteCreatureId::Zombie:      return TEXT("ZOMBIE");
	case EUniteCreatureId::Grandma:     return TEXT("GRANDMA");
	case EUniteCreatureId::Kim:         return TEXT("KIM");
	default:                            return TEXT("BYE");
	}
}

FString FUniteContractBridge::ToLaneLetter(EUniteCreatureId Id)
{
	switch (Id)
	{
	case EUniteCreatureId::UnitreeR1A5: return TEXT("R");
	case EUniteCreatureId::Matt:        return TEXT("M");
	case EUniteCreatureId::Zombie:      return TEXT("Z");
	case EUniteCreatureId::Grandma:     return TEXT("G");
	case EUniteCreatureId::Kim:         return TEXT("K");
	default:                            return TEXT("BYE");
	}
}

EUniteCreatureId FUniteContractBridge::FromSlug(const FString& Slug)
{
	if (Slug.Equals(TEXT("unitree_r1_a5"), ESearchCase::IgnoreCase)) return EUniteCreatureId::UnitreeR1A5;
	if (Slug.Equals(TEXT("matt"), ESearchCase::IgnoreCase))          return EUniteCreatureId::Matt;
	if (Slug.Equals(TEXT("zombie"), ESearchCase::IgnoreCase))        return EUniteCreatureId::Zombie;
	if (Slug.Equals(TEXT("grandma"), ESearchCase::IgnoreCase))       return EUniteCreatureId::Grandma;
	if (Slug.Equals(TEXT("kim"), ESearchCase::IgnoreCase))           return EUniteCreatureId::Kim;
	return EUniteCreatureId::Bye;
}

static bool VerifyAgainstHashes(
	const char* ExpectedIface,
	const char* ExpectedMorph,
	const char* ExpectedPhys,
	int ExpectedVersion,
	int ExpectedNObs,
	int ExpectedNAction,
	const FUniteSidecarInfo& Sidecar,
	bool bRequirePortable,
	FString& OutReason)
{
	if (Sidecar.ContractVersion != 0 && Sidecar.ContractVersion != ExpectedVersion)
	{
		OutReason = FString::Printf(TEXT("policy incompatible: contract_version=%d expected=%d"), Sidecar.ContractVersion, ExpectedVersion);
		return false;
	}
	if (Sidecar.NObs != ExpectedNObs || Sidecar.NAction != ExpectedNAction)
	{
		OutReason = FString::Printf(TEXT("policy incompatible: shape %d/%d != %d/%d"), Sidecar.NObs, Sidecar.NAction, ExpectedNObs, ExpectedNAction);
		return false;
	}
	const FString ExpI = UTF8_TO_TCHAR(ExpectedIface);
	const FString ExpM = UTF8_TO_TCHAR(ExpectedMorph);
	const FString ExpP = UTF8_TO_TCHAR(ExpectedPhys);
	if (Sidecar.InterfaceSha256 != ExpI || Sidecar.MorphologySha256 != ExpM || Sidecar.PhysicsSha256 != ExpP)
	{
		OutReason = FString::Printf(
			TEXT("policy incompatible: hash mismatch (sidecar iface=%s morph=%s phys=%s | contract iface=%s morph=%s phys=%s)"),
			*Sidecar.InterfaceSha256.Left(16), *Sidecar.MorphologySha256.Left(16), *Sidecar.PhysicsSha256.Left(16),
			*ExpI.Left(16), *ExpM.Left(16), *ExpP.Left(16));
		return false;
	}
	if (bRequirePortable && !Sidecar.bPortable)
	{
		OutReason = TEXT("policy incompatible: portable=false (R41 requires portable=true)");
		return false;
	}
	OutReason.Empty();
	return true;
}

bool FUniteContractBridge::VerifySidecar(
	EUniteCreatureId Id,
	const FUniteSidecarInfo& Sidecar,
	bool bRequirePortable,
	FString& OutReason)
{
	switch (Id)
	{
	case EUniteCreatureId::UnitreeR1A5:
		return VerifyAgainstHashes(
			UniteContract_unitree_r1_a5::kInterfaceSha256, UniteContract_unitree_r1_a5::kMorphologySha256,
			UniteContract_unitree_r1_a5::kPhysicsSha256, UniteContract_unitree_r1_a5::kContractVersion,
			UniteContract_unitree_r1_a5::kNObs, UniteContract_unitree_r1_a5::kNAction, Sidecar, bRequirePortable, OutReason);
	case EUniteCreatureId::Kim:
		return VerifyAgainstHashes(
			UniteContract_kim::kInterfaceSha256, UniteContract_kim::kMorphologySha256,
			UniteContract_kim::kPhysicsSha256, UniteContract_kim::kContractVersion,
			UniteContract_kim::kNObs, UniteContract_kim::kNAction, Sidecar, bRequirePortable, OutReason);
	case EUniteCreatureId::Grandma:
		return VerifyAgainstHashes(
			UniteContract_grandma::kInterfaceSha256, UniteContract_grandma::kMorphologySha256,
			UniteContract_grandma::kPhysicsSha256, UniteContract_grandma::kContractVersion,
			UniteContract_grandma::kNObs, UniteContract_grandma::kNAction, Sidecar, bRequirePortable, OutReason);
	case EUniteCreatureId::Zombie:
		return VerifyAgainstHashes(
			UniteContract_zombie::kInterfaceSha256, UniteContract_zombie::kMorphologySha256,
			UniteContract_zombie::kPhysicsSha256, UniteContract_zombie::kContractVersion,
			UniteContract_zombie::kNObs, UniteContract_zombie::kNAction, Sidecar, bRequirePortable, OutReason);
	case EUniteCreatureId::Matt:
		return VerifyAgainstHashes(
			UniteContract_matt::kInterfaceSha256, UniteContract_matt::kMorphologySha256,
			UniteContract_matt::kPhysicsSha256, UniteContract_matt::kContractVersion,
			UniteContract_matt::kNObs, UniteContract_matt::kNAction, Sidecar, bRequirePortable, OutReason);
	default:
		OutReason = TEXT("policy incompatible: unknown or BYE creature id");
		return false;
	}
}

bool FUniteContractBridge::LoadSidecarJsonFile(const FString& JsonFilePath, FUniteSidecarInfo& OutSidecar, FString& OutError)
{
	FString Raw;
	if (!FFileHelper::LoadFileToString(Raw, *JsonFilePath))
	{
		OutError = FString::Printf(TEXT("policy incompatible: missing sidecar %s"), *JsonFilePath);
		return false;
	}
	TSharedPtr<FJsonObject> Obj;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
	if (!FJsonSerializer::Deserialize(Reader, Obj) || !Obj.IsValid())
	{
		OutError = FString::Printf(TEXT("policy incompatible: invalid JSON in %s"), *JsonFilePath);
		return false;
	}
	Obj->TryGetStringField(TEXT("policy_name"), OutSidecar.PolicyName);
	Obj->TryGetStringField(TEXT("interface_sha256"), OutSidecar.InterfaceSha256);
	Obj->TryGetStringField(TEXT("morphology_sha256"), OutSidecar.MorphologySha256);
	Obj->TryGetStringField(TEXT("physics_sha256"), OutSidecar.PhysicsSha256);
	Obj->TryGetNumberField(TEXT("contract_version"), OutSidecar.ContractVersion);
	Obj->TryGetNumberField(TEXT("n_obs"), OutSidecar.NObs);
	Obj->TryGetNumberField(TEXT("n_action"), OutSidecar.NAction);
	Obj->TryGetBoolField(TEXT("portable"), OutSidecar.bPortable);
	return true;
}

void FUniteContractBridge::BuildObs(
	EUniteCreatureId Id,
	const float* RoleJointPos,
	const float* RoleJointVel,
	const float* PelvisQuatWxyz,
	const float* PelvisAngVel,
	const float* PrevAction,
	const float* CmdVxVyWz,
	float GaitPhase,
	float* OutObs131) noexcept
{
	switch (Id)
	{
	case EUniteCreatureId::UnitreeR1A5:
		UniteContract_unitree_r1_a5::BuildObs(RoleJointPos, RoleJointVel, PelvisQuatWxyz, PelvisAngVel, PrevAction, CmdVxVyWz, GaitPhase, OutObs131);
		break;
	case EUniteCreatureId::Kim:
		UniteContract_kim::BuildObs(RoleJointPos, RoleJointVel, PelvisQuatWxyz, PelvisAngVel, PrevAction, CmdVxVyWz, GaitPhase, OutObs131);
		break;
	case EUniteCreatureId::Grandma:
		UniteContract_grandma::BuildObs(RoleJointPos, RoleJointVel, PelvisQuatWxyz, PelvisAngVel, PrevAction, CmdVxVyWz, GaitPhase, OutObs131);
		break;
	case EUniteCreatureId::Zombie:
		UniteContract_zombie::BuildObs(RoleJointPos, RoleJointVel, PelvisQuatWxyz, PelvisAngVel, PrevAction, CmdVxVyWz, GaitPhase, OutObs131);
		break;
	case EUniteCreatureId::Matt:
		UniteContract_matt::BuildObs(RoleJointPos, RoleJointVel, PelvisQuatWxyz, PelvisAngVel, PrevAction, CmdVxVyWz, GaitPhase, OutObs131);
		break;
	default:
		std::memset(OutObs131, 0, sizeof(float) * kNObs);
		break;
	}
}

void FUniteContractBridge::MapAction(EUniteCreatureId Id, const float* RawAction28, float* OutRoleTargets28) noexcept
{
	switch (Id)
	{
	case EUniteCreatureId::UnitreeR1A5: UniteContract_unitree_r1_a5::MapAction(RawAction28, OutRoleTargets28); break;
	case EUniteCreatureId::Kim:         UniteContract_kim::MapAction(RawAction28, OutRoleTargets28); break;
	case EUniteCreatureId::Grandma:     UniteContract_grandma::MapAction(RawAction28, OutRoleTargets28); break;
	case EUniteCreatureId::Zombie:      UniteContract_zombie::MapAction(RawAction28, OutRoleTargets28); break;
	case EUniteCreatureId::Matt:        UniteContract_matt::MapAction(RawAction28, OutRoleTargets28); break;
	default: std::memset(OutRoleTargets28, 0, sizeof(float) * kNAction); break;
	}
}
