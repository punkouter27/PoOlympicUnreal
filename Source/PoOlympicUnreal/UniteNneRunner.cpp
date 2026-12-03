#include "UniteNneRunner.h"
#include "PoOlympicUnreal.h"
#include "NNE.h"
#include "NNEModelData.h"

FUniteNneRunner::FUniteNneRunner()
{
	// Pre-allocate once (R34: zero per-tick allocations)
	InputBuffer.SetNumZeroed(FUniteContractBridge::kNObs);
	OutputBuffer.SetNumZeroed(FUniteContractBridge::kNAction);
	InputBindings.SetNum(1);
	OutputBindings.SetNum(1);
	InputBindings[0] = { InputBuffer.GetData(), static_cast<uint64>(InputBuffer.Num() * sizeof(float)) };
	OutputBindings[0] = { OutputBuffer.GetData(), static_cast<uint64>(OutputBuffer.Num() * sizeof(float)) };
}

bool FUniteNneRunner::BindPolicy(
	EUniteCreatureId InCreature,
	UNNEModelData* ModelData,
	const FUniteSidecarInfo& Sidecar,
	bool bRequirePortable,
	FString& OutStatus)
{
	bBound = false;
	ModelInstance.Reset();
	Creature = InCreature;

	FString Reason;
	if (!FUniteContractBridge::VerifySidecar(InCreature, Sidecar, bRequirePortable, Reason))
	{
		LastStatus = Reason;
		OutStatus = Reason;
		UE_LOG(LogPoOlympic, Error, TEXT("[UNITE R14] Refused policy for %s: %s"), *FUniteContractBridge::ToSlug(InCreature), *Reason);
		return false;
	}

	if (!ModelData)
	{
		LastStatus = TEXT("policy incompatible: null NNEModelData");
		OutStatus = LastStatus;
		return false;
	}

	// Prefer NNERuntimeORTCpu; fallback to NNERuntimeBasicCpu (R34: CPU backend only for 131->28 MLP)
	TWeakInterfacePtr<INNERuntimeCPU> Runtime = UE::NNE::GetRuntime<INNERuntimeCPU>(TEXT("NNERuntimeORTCpu"));
	if (!Runtime.IsValid())
	{
		Runtime = UE::NNE::GetRuntime<INNERuntimeCPU>(TEXT("NNERuntimeBasicCpu"));
	}
	if (!Runtime.IsValid())
	{
		LastStatus = TEXT("policy incompatible: no NNE CPU runtime available");
		OutStatus = LastStatus;
		return false;
	}

	TSharedPtr<UE::NNE::IModelCPU> Model = Runtime->CreateModelCPU(ModelData);
	if (!Model.IsValid())
	{
		LastStatus = TEXT("policy incompatible: NNE CreateModelCPU failed");
		OutStatus = LastStatus;
		return false;
	}

	ModelInstance = Model->CreateModelInstanceCPU();
	if (!ModelInstance.IsValid())
	{
		LastStatus = TEXT("policy incompatible: NNE CreateModelInstanceCPU failed");
		OutStatus = LastStatus;
		return false;
	}

	const TArray<UE::NNE::FTensorShape> InputShapes = {
		UE::NNE::FTensorShape::Make({ 1u, static_cast<uint32>(FUniteContractBridge::kNObs) })
	};
	if (ModelInstance->SetInputTensorShapes(InputShapes) != UE::NNE::IModelInstanceCPU::ESetInputTensorShapesStatus::Ok)
	{
		ModelInstance.Reset();
		LastStatus = TEXT("policy incompatible: SetInputTensorShapes failed for [1, 131]");
		OutStatus = LastStatus;
		return false;
	}

	bBound = true;
	LastStatus = FString::Printf(TEXT("OK (%s, portable=%s)"), *Sidecar.PolicyName, Sidecar.bPortable ? TEXT("true") : TEXT("false"));
	OutStatus = LastStatus;
	return true;
}

bool FUniteNneRunner::RunStep(const float* InObs131, float* OutAction28) noexcept
{
	if (!bBound || !ModelInstance.IsValid() || !InObs131 || !OutAction28)
	{
		return false;
	}
	FMemory::Memcpy(InputBuffer.GetData(), InObs131, sizeof(float) * FUniteContractBridge::kNObs);
	const auto Status = ModelInstance->RunSync(InputBindings, OutputBindings);
	if (Status != UE::NNE::IModelInstanceCPU::ERunSyncStatus::Ok)
	{
		return false;
	}
	FMemory::Memcpy(OutAction28, OutputBuffer.GetData(), sizeof(float) * FUniteContractBridge::kNAction);
	return true;
}
