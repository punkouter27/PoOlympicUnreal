#pragma once

#include "CoreMinimal.h"
#include "UniteContractBridge.h"
#include "NNERuntimeCPU.h"

class UNNEModelData;

/**
 * Zero-allocation UE5 NNE ONNX Runtime CPU policy runner (RULES.md R14, R34, R41).
 * Allocates 131-float input and 28-float output buffers once at Bind() time.
 * Refuses to bind if sidecar verification fails.
 */
class POOLYMPICUNREAL_API FUniteNneRunner
{
public:
	FUniteNneRunner();

	bool BindPolicy(
		EUniteCreatureId InCreature,
		UNNEModelData* ModelData,
		const FUniteSidecarInfo& Sidecar,
		bool bRequirePortable,
		FString& OutStatus);

	bool IsBound() const noexcept { return bBound; }
	const FString& GetLastStatus() const noexcept { return LastStatus; }

	/** Run 131->28 inference with zero heap allocations (R34). */
	bool RunStep(const float* InObs131, float* OutAction28) noexcept;

private:
	EUniteCreatureId Creature = EUniteCreatureId::Bye;
	bool bBound = false;
	FString LastStatus;

	TSharedPtr<UE::NNE::IModelInstanceCPU> ModelInstance;
	TArray<float> InputBuffer;
	TArray<float> OutputBuffer;
	TArray<UE::NNE::FTensorBindingCPU> InputBindings;
	TArray<UE::NNE::FTensorBindingCPU> OutputBindings;
};
