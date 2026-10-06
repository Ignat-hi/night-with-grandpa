// GNClothGateTick.cpp -- STAGED SNIPPET. NOT APPLIED. NOT COMPILED.
//
// =====================================================================================
// THE ONE PIECE OF OUTCOME #9 THAT IS MEASURED UNBUILT
//
// _staging/build/setup_cloak_cloth.py:1756 records it, this session:
//
//     RESULT["gate"].append({"part": "per_frame_driver", "state": "UNBUILT", ...
// _staging/build/setup_cloak_cloth.py:1769 warns, this session:
//
//     "cloak simulates unconditionally until the Blueprint gate exists."
//
// That script's stage 3 applies only the STATIC half (VisibilityBasedAnimTickOption,
// NeverTickPose, screen-render-state) and writes a one-shot suspend. The per-frame driver
// was handed on. This file is that driver.
//
// WHY PROJECT TICK AND NOT A TIMER
// AGNThreat already ticks. Measured this session:
//     Source/GrandpaNight/GNThreat.cpp:580     PrimaryActorTick.bCanEverTick = true;
//     Source/GrandpaNight/GNThreat.cpp:1336    void AGNThreat::Tick(float DeltaSeconds)
//     Source/GrandpaNight/GNThreat.cpp:1347-1348  UpdateMovement / TransitionCheck
// Adding a 5 Hz SetTimer (which _staging/build/CLOTH_SETUP.md section 6.3 proposes) puts a
// second clock on an actor that already has one, for no benefit, and it costs a timer handle
// plus an EndPlay clear.
//
// ⛔ THE ORDERING BUG THIS PLACES FIRST, AND IT IS THE WHOLE POINT
// AGNThreat::Tick returns early when the threat is disabled:
//     Source/GrandpaNight/GNThreat.cpp:1340-1343
//         if (!bEnabled)
//         {
//             return;
//         }
// A gate appended at the END of Tick therefore STOPS GATING whenever bEnabled goes false.
// The cloak keeps simulating off-screen through every disabled period -- which is most of
// the night, given the state machine. The gate goes BEFORE that guard, unconditionally.
//
// WHY WasRecentlyRendered AND NOT A FRUSTUM TEST
//     Engine/Source/Runtime/Engine/Classes/Components/PrimitiveComponent.h:998
//         UFUNCTION(Category = "Rendering", BlueprintCallable,
//                   meta=(DisplayName="Was Component Recently Rendered", ...))
//     :999
//         ENGINE_API bool WasRecentlyRendered(float Tolerance = 0.2f) const;
// It is ALREADY hysteretic -- it latches on any render inside the tolerance window -- so
// adding a second manual threshold on top of it only introduces a new one-frame window to
// get wrong. Measured tolerance 0.25 s against a 0.20 s tick interval: the tolerance is
// deliberately LARGER than the period, so the sim resumes BEFORE the character is on
// screen and the first visible frame is never a frozen pose. Invert those two numbers and
// you ship a visible snap in a horror game where the player is looking straight at it.
//
// WHY SUSPEND AND NOT SetEnableSimulation(false)
//     ClothComponent.h:149  void SuspendSimulation() { bSuspendSimulation = true; }
//     ClothComponent.h:153  void ResumeSimulation()  { bSuspendSimulation = false; }
//     ClothComponent.h:160  IsSimulationSuspended()  -- BlueprintCallable
//     ClothComponent.cpp:112
//         return bSuspendSimulation || !IsSimulationEnabled();
// SUSPEND HOLDS THE LAST SIMULATED POSE. SetEnableSimulation(false) (ClothComponent.h:164)
// drops back to the SKINNED pose, which on a hood is a visible pop. Never use it for this.
//
// ⛔ THE ASSERTION TRAP IN IsSimulationSuspended, AND WHY THE TEST MUST NOT NAIVELY
//    ASSERT "not suspended" AFTER ResumeSimulation()
//     ClothComponent.cpp:115-120
//         bool UChaosClothComponent::IsSimulationEnabled() const
//         {
//             static IConsoleVariable* const CVarClothPhysics =
//                 IConsoleManager::Get().FindConsoleVariable(TEXT("p.ClothPhysics"));
//             return bEnableSimulation && ClothSimulationProxy.IsValid()
//                 && (!CVarClothPhysics || CVarClothPhysics->GetBool());
//         }
// IsSimulationSuspended() returns true when the PROXY IS NOT YET VALID, or when
// p.ClothPhysics is 0. So ResumeSimulation() followed by an immediate
// TestFalse(IsSimulationSuspended()) FAILS on a component whose proxy has not been built
// -- which is every component in the first frames after registration, and every component
// whose asset failed to build. The test therefore asserts the FLAG through
// SuspendSimulation/ResumeSimulation round-tripping plus a settle, not through
// IsSimulationSuspended() alone. See GNClothAssetTests.cpp Test.SuspensionFlagRoundTrips.
//
// WHERE THE FLAG IS ACTUALLY CONSUMED -- the proof that this is the right lever
//     Engine/Plugins/ChaosClothAsset/Source/ChaosClothAssetEngine/Private/
//         ChaosClothAsset/ClothSimulationProxy.cpp:453
//         bIsSimulating = (DeltaTime > 0.f && !ClothComponentAdapter.IsSimulationSuspended()
//                                       && bIsSolverEnabled);
//     .../ClothComponent.cpp:312 and :361
//         RegisterEndTick(ShouldUseEndTickWait() && !IsSimulationSuspended() && ...);
//     .../ClothComponent.cpp:399
//         if (!ShouldUseEndTickWait() && !IsSimulationSuspended() && ...)
//
// AND WHAT IS **NOT** A LEVER -- there is no automatic visibility hook in 5.8
//     .../ClothComponent.cpp UpdateVisibility() only computes
//     bHasValidRenderDataForVisibility from the LOD and calls SetVisibility. It never
//     touches bSuspendSimulation (ClothComponent.h:463) or bEnableSimulation (:459).
// `p.ClothPhysics` is a GLOBAL kill switch, free to test with, and useless for "only while
// on screen" because it stops every cloak in the world at once.
//
// BUILD.cs: add "ChaosClothAssetEngine" to GrandpaNight.Build.cs Private deps (this file's
// include is ChaosClothAsset/ClothComponent.h). NOT APPLIED -- not this lane's file.
// =====================================================================================

#include "ChaosClothAsset/ClothComponent.h"

#include "GNThreat.h"
#include "Components/SkeletalMeshComponent.h"

// --- GNThreat.h, private section. Add next to the other private helpers. ---------------
//
//     /**
//      * Simulate the cloak only while it is on screen. Suspend HOLDS THE LAST POSE, so the
//      * character walks in when it re-acquires instead of snapping to its skinned pose.
//      * Called from Tick BEFORE the bEnabled early-out -- see the .cpp for why that order
//      * is load-bearing.
//      */
//     void UpdateClothVisibilityGate();
//
//     /** Resolved once in BeginPlay. Null is a loud failure, not a silent skip. */
//     UPROPERTY(Transient)
//     TObjectPtr<UChaosClothComponent> ClothComponent = nullptr;
//
//     /** Seconds between gate evaluations. Must be SMALLER than GateRenderTolerance. */
//     static constexpr float ClothGateTickInterval = 0.20f;
//
//     /** Must be LARGER than ClothGateTickInterval, so the sim resumes before the
//      *  character is on screen and the first visible frame is never frozen. */
//     static constexpr float GateRenderTolerance = 0.25f;
//
//     float ClothGateAccumulator = 0.0f;

// --- GNThreat.cpp, additions ----------------------------------------------------------

void AGNThreat::UpdateClothVisibilityGate()
{
	if (!ClothComponent)
	{
		return;
	}

	// Engine/.../Components/PrimitiveComponent.h:999
	//   ENGINE_API bool WasRecentlyRendered(float Tolerance = 0.2f) const;
	// Already hysteretic. Do NOT stack a second manual threshold on it.
	USkeletalMeshComponent* SkelMesh = GetMesh();
	const bool bInFrame = SkelMesh ? SkelMesh->WasRecentlyRendered(GateRenderTolerance) : false;

	if (bInFrame)
	{
		if (ClothComponent->IsSimulationSuspended())
		{
			// ClothComponent.h:153
			ClothComponent->ResumeSimulation();
		}
	}
	else if (!ClothComponent->IsSimulationSuspended())
	{
		// ClothComponent.h:149. G1, never G2: this keeps the last pose.
		// SetEnableSimulation(false) (ClothComponent.h:164) snaps to the skinned pose and
		// the pop is visible in exactly the shot this project cares about.
		ClothComponent->SuspendSimulation();
	}
}

// AGNThreat.cpp, in BeginPlay, after Super::BeginPlay() ------------------------------
//
//     ClothComponent = FindComponentByClass<UChaosClothComponent>();
//     if (!ClothComponent)
//     {
//         // Loud, once, at BeginPlay -- not a silent return. A cloak that simulates
//         // unconditionally is a performance bug that looks like a correct build.
//         UE_LOG(LogGNThreat, Error,
//                TEXT("GNThreat %s: no UChaosClothComponent. The sim-only-in-frame gate "
//                     "cannot be applied and the cloak will simulate unconditionally."),
//                *GetName());
//     }

// AGNThreat.cpp, in Tick, at the TOP -- BEFORE the `if (!bEnabled) return;` -------------
//
//     // The gate runs before the bEnabled early-out on purpose. After it, a disabled
//     // threat stops gating and keeps simulating off-screen, which is most of the night.
//     ClothGateAccumulator += DeltaSeconds;
//     if (ClothGateAccumulator >= ClothGateTickInterval)
//     {
//         ClothGateAccumulator = 0.0f;
//         UpdateClothVisibilityGate();
//     }
//
//     Super::Tick(DeltaSeconds);   <-- the existing call stays where it is
//
// AGNThreat.cpp, in EndPlay ------------------------------------------------------------
//
//     // Nothing to clear: this is an accumulator on the actor, not a timer handle. That is
//     // the other reason the project tick beat the 5 Hz SetTimer.

// BLUEPRINT EQUIVALENT, if BP_Threat is ever edited (Phase B, SHA-verified before+after)
// --------------------------------------------------------------------------------------
//   BP_Threat.uasset is byte-identical to HEAD:
//     109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D, 77,735 B
//   and has been regressed twice this session. The C++ path above avoids the blueprint
//   entirely, which is the recommended route.
//
//   Event Tick (Interval 0.20, Loop On, Start With Tick Enabled OFF)
//     -> Was Component Recently Rendered (Tolerance 0.25)
//     -> Branch
//        True  -> Is Simulation Suspended? -> True -> Resume Simulation
//        False -> Is Simulation Suspended? -> False -> Suspend Simulation
