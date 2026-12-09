// Night with Grandpa - the GN_Endoskeleton collision profile (ROADMAP P1-9).
//
// WHY THIS FILE
// =============
// The PhysicsAsset work (E4 / W17-PhysLib) gave Grandpa 18 real limb bodies, but bodies
// alone cannot stop the player: ACharacter puts its mesh on the engine's "CharacterMesh"
// profile, which is QueryOnly with Pawn=ECR_Ignore (BaseEngine.ini:3114), so a limb body
// is detectable and cannot obstruct (GNThreat.h:518-530). The fix is the named profile
// this file pins: AGNThreat::ApplyEndoskeletonCollision applies "GN_Endoskeleton", and
// that profile's row lives in Config/DefaultEngine.ini.
//
// THE THREE FAILURES THIS FILE EXISTS TO CATCH, each of which is silent on screen:
//
//   1. THE ROW IS DELETED OR RENAMED. ApplyEndoskeletonCollision then falls back to
//      PhysicsActor + a hand-written channel table (the measured old behaviour), and the
//      BeginPlay log says profile=Custom. Nothing crashes; the name just stops meaning
//      anything, and the next reader cannot tell the designed table from an ad-hoc one.
//   2. THE ROW PARSES TO THE WRONG TABLE. A misspelt channel ("WorldStatc") is logged by
//      LoadCustomResponses as a warning (CollisionProfile.cpp:714-717) and silently
//      leaves that channel at its default ECR_Block - here that would mean the limb
//      bodies start blocking level geometry and each other.
//   3. THE PROJECT'S ROW IS SHADOWED OR DUPLICATED. FillProfileData deletes earlier
//      same-name entries and keeps the last one (CollisionProfile.cpp:607-630), so two
//      rows named GN_Endoskeleton are not an error the engine reports - one of them just
//      wins. This file asserts there is exactly one.
//
// THE ENGINE PLUMBING, MEASURED IN THIS TREE, because it is the reason a COMPONENT
// profile is the right lever for a per-bone skeletal mesh (and the reason a reviewer
// might otherwise think it is not):
//
//   * USkeletalMeshComponent::InstantiatePhysicsAsset copies each body's
//     UBodySetup::DefaultInstance into its FBodyInstance (SkeletalMeshComponentPhysics.cpp:1029)
//     and the generator never writes a profile name into DefaultInstance, so every limb
//     body starts at FBodyInstance's constructor default: CollisionProfileName=Custom
//     (BodyInstance.cpp:397) with an all-ECR_Block response container
//     (CollisionProfile.cpp:390).
//   * At filter-build time FBodyInstance::BuildBodyFilterData intersects that container
//     with the SKELETAL MESH COMPONENT's own: UseChannel comes from
//     SkelMeshComp->GetCollisionObjectType() and UseResponse is
//     CreateMinContainer(body, SkelMeshComp->BodyInstance.CollisionResponses)
//     (BodyInstance.cpp:4816-4844). CreateMinContainer is a per-channel FMath::Min
//     (PhysUtils.cpp:249-257), i.e. the most restrictive response wins.
//   * So the component profile's six entries ARE the limb bodies' world filter, and the
//     named profile is the declaration of that table, not a decoration.
//
// WHAT THIS FILE DOES NOT COVER, AND WHERE THAT COVERAGE LIVES
// ------------------------------------------------------------
//   * A Blueprint child (BP_Threat) or a level overriding the mesh's collision in its
//     construction script, and the BeginPlay re-apply that responds to it: the spawned-
//     threat tests in GNNThreatCollisionTests.cpp (ProfileSurvivesBeginPlayReapply)
//     own that path, with a real world.
//   * Whether a limb capsule actually stops the player's capsule in the solver. That is
//     the PIE gate (PHYSICS_REBUILD.md 7 V2.3), not a headless assertion.
//
// TEST 3'S LIMIT, stated because it is a real one: it reads the AGNThreat CLASS DEFAULT
// OBJECT's mesh, i.e. the constructor-time authored setup. That is the exact value a
// Blueprint archetype inherits, but it is not a spawned instance and it has not run
// BeginPlay. It is the world-free half of the contract; the world-backed half is the
// other file's.

#include "Misc/AutomationTest.h"

#include "Components/SkeletalMeshComponent.h"
#include "CoreGlobals.h"
#include "Engine/CollisionProfile.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UObject/UObjectGlobals.h"

#include "GNThreat.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNPhysicsProfileTestPrivate
{
	// Exactly one filter (ProductFilter, the project's own contract for project-design
	// assertions, not engine behaviour) and one application context (EditorContext -
	// the suite of record runs in UnrealEditor-Cmd). No NonNullRHI, so this stays
	// runnable under -nullrhi.
	static constexpr EAutomationTestFlags Flags =
		EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

	// TWO constants, because GConfig and the ini file spell a section
	// differently. GConfig->GetArray wants the bare name (:185); the ini file's
	// header line carries the brackets ("[/Script/Engine.CollisionProfile]",
	// Config/DefaultEngine.ini:980). One shared constant compared the bracketed
	// file line to the bare name and could never match - the exactly-once
	// assertion reported 0 against a file that does declare the section.
	static const TCHAR* const SectionName = TEXT("/Script/Engine.CollisionProfile");
	static const TCHAR* const SectionHeader = TEXT("[/Script/Engine.CollisionProfile]");
	static const TCHAR* const ProfilesKey = TEXT("Profiles");
	static const TCHAR* const ProfileName = TEXT("GN_Endoskeleton");

	// The row, as the config file must spell it. These are the design's own table
	// (_staging/roadmap/design_physicsasset.md section 2.5). Kept as fragments rather
	// than a full-line literal so a reordering of CustomResponses is not a failure -
	// the semantic assertions in test 2 are the authority; this is the file-level
	// proof that the row is in the PROJECT's ini and not inherited from BaseEngine.
	static const TCHAR* const RequiredFragments[] =
	{
		TEXT("Name=\"GN_Endoskeleton\""),
		TEXT("CollisionEnabled=QueryAndPhysics"),
		TEXT("ObjectTypeName=\"PhysicsBody\""),
		TEXT("(Channel=\"Pawn\",Response=ECR_Block)"),
		TEXT("(Channel=\"WorldStatic\",Response=ECR_Ignore)"),
		TEXT("(Channel=\"WorldDynamic\",Response=ECR_Ignore)"),
		TEXT("(Channel=\"Visibility\",Response=ECR_Ignore)"),
		TEXT("(Channel=\"Camera\",Response=ECR_Ignore)"),
		TEXT("(Channel=\"PhysicsBody\",Response=ECR_Ignore)"),
	};

	/** Counts merged "Profiles" entries whose Name is exactly GN_Endoskeleton. */
	static int32 CountNamedProfileEntries(const TArray<FString>& Entries)
	{
		int32 Count = 0;
		for (const FString& Entry : Entries)
		{
			// Name="..." rather than a bare substring: the HelpMessage also mentions the
			// endoskeleton, and a bare Contains would count that too.
			if (Entry.Contains(TEXT("Name=\"GN_Endoskeleton\"")))
			{
				++Count;
			}
		}
		return Count;
	}
}

// ===========================================================================
// 1. The row is in the PROJECT's Config/DefaultEngine.ini, exactly once, and
//    the config system parses it into the Engine profile hierarchy.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsProfileIsDeclaredInTheProjectIni,
	"NightWithGrandpa.GNThreat.Collision.EndoskeletonProfileIsDeclaredInTheProjectIni",
	GNPhysicsProfileTestPrivate::Flags)

bool FGNPhysicsProfileIsDeclaredInTheProjectIni::RunTest(const FString& Parameters)
{
	using namespace GNPhysicsProfileTestPrivate;

	const FString ProjectIni = FPaths::ProjectConfigDir() / TEXT("DefaultEngine.ini");
	FString IniText;
	if (!TestTrue(*FString::Printf(TEXT("the project ini is readable at %s"), *ProjectIni),
			FFileHelper::LoadFileToString(IniText, *ProjectIni)))
	{
		return false;
	}

	// Line-based, because the row is an array-add and its position in the file is what
	// proves it is OURS: BaseEngine.ini has no profile of this name, and 40 000 lines of
	// engine config would make a bare Contains() pass on a comment.
	TArray<FString> Lines;
	IniText.ParseIntoArray(Lines, TEXT("\n"), /*bCullEmpty=*/false);

	int32 SectionHeaders = 0;
	int32 ProfileRows = 0;
	FString ProfileRow;
	for (FString Line : Lines)
	{
		Line.TrimStartAndEndInline();
		if (Line == SectionHeader)
		{
			++SectionHeaders;
		}
		else if (Line.StartsWith(TEXT("+Profiles=")) && Line.Contains(TEXT("Name=\"GN_Endoskeleton\"")))
		{
			++ProfileRows;
			ProfileRow = MoveTemp(Line);
		}
	}

	TestEqual(TEXT("the project ini declares the CollisionProfile section exactly once"),
		SectionHeaders, 1);
	TestEqual(TEXT("the project ini adds exactly one GN_Endoskeleton profile row"),
		ProfileRows, 1);

	if (ProfileRows == 1)
	{
		for (const TCHAR* Fragment : RequiredFragments)
		{
			TestTrue(*FString::Printf(TEXT("the GN_Endoskeleton row carries %s"), Fragment),
				ProfileRow.Contains(Fragment));
		}
	}

	// The config system's own view of the same hierarchy. This is the half that proves
	// the line is not merely present but PARSEABLE as an array entry: GEngineIni is the
	// merged BaseEngine + DefaultEngine hierarchy (the same document UCollisionProfile's
	// UObject config loader reads), and a malformed row would not appear here.
	TArray<FString> MergedEntries;
	const int32 MergedCount = GConfig->GetArray(SectionName, ProfilesKey, MergedEntries, GEngineIni);
	TestTrue(TEXT("GConfig resolves the Engine profile hierarchy"), MergedCount > 0);
	TestEqual(TEXT("exactly one merged Profiles entry is named GN_Endoskeleton"),
		GNPhysicsProfileTestPrivate::CountNamedProfileEntries(MergedEntries), 1);

	return true;
}

// ===========================================================================
// 2. The engine's parsed template is the designed one: QueryAndPhysics,
//    PhysicsBody, Pawn=Block, the five Ignores, and the two unlisted channels
//    left at the all-Block default.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsProfileResolvesToTheDesignedTable,
	"NightWithGrandpa.GNThreat.Collision.EndoskeletonProfileResolvesToTheDesignedTable",
	GNPhysicsProfileTestPrivate::Flags)

bool FGNPhysicsProfileResolvesToTheDesignedTable::RunTest(const FString& Parameters)
{
	using namespace GNPhysicsProfileTestPrivate;

	UCollisionProfile* const Profiles = UCollisionProfile::Get();
	if (!TestNotNull(TEXT("UCollisionProfile::Get() resolves"), Profiles))
	{
		return false;
	}

	// UCollisionProfile::GetProfileTemplate(FName, FCollisionResponseTemplate&) is
	// CollisionProfile.h:219; the singleton initializer is CollisionProfile.cpp:57-70.
	FCollisionResponseTemplate Template;
	if (!TestTrue(TEXT("GN_Endoskeleton resolves through UCollisionProfile::GetProfileTemplate"),
			Profiles->GetProfileTemplate(FName(ProfileName), Template)))
	{
		// Without the template every assertion below would compare against a
		// zero-initialized struct and report nonsense. Fail now, with the reason.
		return false;
	}

	TestEqual(TEXT("collision enabled is QueryAndPhysics, or a limb body cannot obstruct"),
		static_cast<int32>(Template.CollisionEnabled.GetValue()),
		static_cast<int32>(ECollisionEnabled::QueryAndPhysics));
	TestEqual(TEXT("object type is PhysicsBody, the honest type for a physics-asset mesh"),
		static_cast<int32>(Template.ObjectType.GetValue()),
		static_cast<int32>(ECC_PhysicsBody));

	// The one channel the whole change exists for.
	TestEqual(TEXT("Pawn -> Block: a limb rod must stop the player's capsule"),
		static_cast<int32>(Template.ResponseToChannels.GetResponse(ECC_Pawn)),
		static_cast<int32>(ECR_Block));

	// The five ignores, each with the reason it is an ignore (the full argument is in
	// GNThreat.cpp's ApplyEndoskeletonCollision and is not repeated here).
	struct FExpectedChannel
	{
		ECollisionChannel Channel;
		ECollisionResponse Response;
		const TCHAR* Reason;
	};
	static const FExpectedChannel Expected[] =
	{
		{ ECC_WorldStatic,  ECR_Ignore, TEXT("the R44/H96 movement capsule owns level geometry") },
		{ ECC_WorldDynamic, ECR_Ignore, TEXT("same reason as WorldStatic") },
		{ ECC_Visibility,   ECR_Ignore, TEXT("sight is not a sense this AI uses") },
		{ ECC_Camera,       ECR_Ignore, TEXT("the player's capsule already blocks Camera") },
		{ ECC_PhysicsBody,  ECR_Ignore, TEXT("the limb bodies must not collide with each other") },
		// Unlisted channels: the profile must leave them at the all-ECR_Block default,
		// which is what the old hand-written table did (FillProfileData seeds every
		// profile from DefaultResponseContainer, CollisionProfile.cpp:676).
		{ ECC_Vehicle,      ECR_Block,  TEXT("not mentioned by the design, so it stays at the default") },
		{ ECC_Destructible, ECR_Block,  TEXT("not mentioned by the design, so it stays at the default") },
	};
	for (const FExpectedChannel& Entry : Expected)
	{
		TestEqual(
			*FString::Printf(TEXT("channel %d is %s - %s"),
				static_cast<int32>(Entry.Channel),
				Entry.Response == ECR_Ignore ? TEXT("Ignore") : TEXT("Block"),
				Entry.Reason),
			static_cast<int32>(Template.ResponseToChannels.GetResponse(Entry.Channel)),
			static_cast<int32>(Entry.Response));
	}

	// (c) ONE row, not two. FillProfileData deletes earlier same-name entries and keeps
	// the last (CollisionProfile.cpp:607-630), so a duplicate silently changes which
	// table wins; it is not an engine error and must be a suite error.
	int32 NamedProfiles = 0;
	for (int32 Index = 0; Index < Profiles->GetNumOfProfiles(); ++Index)
	{
		if (const FCollisionResponseTemplate* const Entry = Profiles->GetProfileByIndex(Index))
		{
			if (Entry->Name == FName(ProfileName))
			{
				++NamedProfiles;
			}
		}
	}
	TestEqual(TEXT("the resolved profile list contains GN_Endoskeleton exactly once"),
		NamedProfiles, 1);

	return true;
}

// ===========================================================================
// 3. The threat's AUTHORED setup maps to the name. World-free: the class
//    default object's mesh, i.e. constructor-time, no spawn and no BeginPlay.
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsProfileThreatCdoCarriesTheName,
	"NightWithGrandpa.GNThreat.Collision.ThreatCdoCarriesTheNamedProfile",
	GNPhysicsProfileTestPrivate::Flags)

bool FGNPhysicsProfileThreatCdoCarriesTheName::RunTest(const FString& Parameters)
{
	using namespace GNPhysicsProfileTestPrivate;

	const AGNThreat* const Threat = GetDefault<AGNThreat>();
	if (!TestNotNull(TEXT("AGNThreat has a class default object"), Threat))
	{
		return false;
	}

	// ACharacter's constructor creates CharacterMesh0, and AGNThreat's constructor calls
	// ApplyEndoskeletonCollision (GNThreat.cpp:895). The profile write is deferred inside
	// a constructor and applied by UPrimitiveComponent::PostInitProperties
	// (PrimitiveComponent.cpp:1808-1814 -> BodyInstance.cpp:683-690), so the CDO's mesh
	// carries the resolved table, not the pending name.
	const USkeletalMeshComponent* const Mesh = Threat->GetMesh();
	if (!TestNotNull(TEXT("the authored threat owns a skeletal mesh component"), Mesh))
	{
		return false;
	}

	TestEqual(TEXT("the authored threat mesh names GN_Endoskeleton rather than Custom"),
		Mesh->GetCollisionProfileName(), FName(ProfileName));
	TestEqual(TEXT("the authored mesh is QueryAndPhysics"),
		static_cast<int32>(Mesh->GetCollisionEnabled()),
		static_cast<int32>(ECollisionEnabled::QueryAndPhysics));
	TestEqual(TEXT("the authored mesh is a PhysicsBody object"),
		static_cast<int32>(Mesh->GetCollisionObjectType()),
		static_cast<int32>(ECC_PhysicsBody));
	TestEqual(TEXT("the authored mesh blocks Pawn"),
		static_cast<int32>(Mesh->GetCollisionResponseToChannel(ECC_Pawn)),
		static_cast<int32>(ECR_Block));

	static const ECollisionChannel Ignored[] =
	{
		ECC_WorldStatic, ECC_WorldDynamic, ECC_Visibility, ECC_Camera, ECC_PhysicsBody
	};
	for (const ECollisionChannel Channel : Ignored)
	{
		TestEqual(*FString::Printf(TEXT("the authored mesh ignores channel %d"), static_cast<int32>(Channel)),
			static_cast<int32>(Mesh->GetCollisionResponseToChannel(Channel)),
			static_cast<int32>(ECR_Ignore));
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
