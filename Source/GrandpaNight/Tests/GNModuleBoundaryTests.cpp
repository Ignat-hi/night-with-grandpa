// GNModuleBoundaryTests.cpp -- added 2026-10-04, after the Shipping target was broken and
// quietly left broken for three days.
//
// THE BREAK THIS EXISTS TO PREVENT
//   Commit a3f2e7b (03.10 18:58:53) added "UnrealEd" to GrandpaNight.Build.cs's private
//   dependency list. The last green Shipping receipt on disk, _staging\build_shipping9.log
//   ("Result: Succeeded", 30.09 02:09:48), PREDATES it by 3 days 16 hours -- so the Shipping
//   target had almost certainly not been built since, and AGENTS.md section 4's "green on both
//   targets" had become a stale claim rather than an optimistic one.
//
//   WHY IT WAS INVISIBLE, and this is the part worth remembering: UnrealEd does not fail to
//   compile. UnrealEd.Build.cs:12-15 is
//       if(!Target.bCompileAgainstEditor)
//       {
//           throw new BuildException("Unable to instantiate UnrealEd module for non-editor targets.");
//       }
//   which fires while UBT is INSTANTIATING MODULE RULES -- before any compile action is
//   scheduled. So the log has zero compiler diagnostics, zero "error C####", and no pointer at
//   all to the line that caused it. An Editor-only build stays perfectly green. The only
//   instrument that sees it is a build of the OTHER target.
//
// ⛔ WHY A COMMENTS-STRIPPING PARSER, OR THIS TEST IS A TRAP
//   GrandpaNight.Build.cs documents its own module choices in comments, and those comments
//   quote module names in double quotes -- including, until 2026-10-04, the literal string
//   "UnrealEd" at what is now the middle of the explanatory block. A naive regex over the raw
//   file reads that comment as a dependency, so the gate would go RED on correct code and the
//   first person to hit it would "fix" it by deleting the explanation. StripBlockComments
//   below runs FIRST, for exactly that reason, and the ordering is load-bearing rather than
//   incidental. The same file also contains "Chaos" and "GeometryCore" inside comment prose,
//   which is why this is not a five-line test.
//
// WHY THIS IS A RUNTIME TEST AND NOT A SCRIPT
//   It has to run inside the suite this project already trusts, headless, on every run. A
//   PowerShell or CI check that nobody invokes is not a gate; this one cannot be skipped
//   without also skipping the rest of the suite, and a gate that is skipped with everything
//   else is exactly the failure mode AGENTS.md 3 trap 5 documents. (The count that used to sit
//   here -- "the 190 other tests" -- was stale the day it was written and is not repeated;
//   the roster of record is the suite's own `Found N automation tests` line.)
//
// RUN
//   UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject -nullrhi -unattended -nopause \
//       -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
//
// ⛔ The `+` IS LOAD-BEARING. RunTests is a PREFIX filter; "NightWithGrandpa" alone silently
//   selects zero tests here and still exits 0. Use _staging\run_suite.ps1 -Tag <name>.

#include "Misc/AutomationTest.h"

#include "Dom/JsonObject.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNModuleBoundaryPrivate
{
	static const TCHAR* kBuildCsRelative = TEXT("Source/GrandpaNight/GrandpaNight.Build.cs");

	/** The dependency lists this test reads. Both are named so the error says which one. */
	static const TCHAR* kDependencyBlocks[] = {
		TEXT("PublicDependencyModuleNames"),
		TEXT("PrivateDependencyModuleNames")
	};

	/**
	 * Remove // to end-of-line and C-style block comments, preserving newlines so that any later
	 * line-based reporting still points at the right line.
	 *
	 * THIS MUST RUN BEFORE ANY MODULE NAME IS EXTRACTED. See the file header: the Build.cs
	 * quotes module names inside its own comments, including the one that broke the build.
	 */
	static FString StripBlockComments(const FString& In)
	{
		FString Out;
		Out.Reserve(In.Len());

		const int32 Len = In.Len();
		int32 i = 0;
		bool bInLine = false;
		bool bInBlock = false;

		while (i < Len)
		{
			const TCHAR C = In[i];
			const TCHAR N = (i + 1 < Len) ? In[i + 1] : TCHAR(0);

			if (bInLine)
			{
				if (C == TEXT('\n')) { bInLine = false; Out.AppendChar(TEXT('\n')); }
				++i;
				continue;
			}
			if (bInBlock)
			{
				if (C == TEXT('*') && N == TEXT('/')) { bInBlock = false; i += 2; continue; }
				if (C == TEXT('\n')) { Out.AppendChar(TEXT('\n')); } // keep line numbers honest
				++i;
				continue;
			}
			if (C == TEXT('/') && N == TEXT('/')) { bInLine = true; i += 2; continue; }
			if (C == TEXT('/') && N == TEXT('*')) { bInBlock = true; i += 2; continue; }

			Out.AppendChar(C);
			++i;
		}
		return Out;
	}

	/**
	 * The module names named inside one AddRange(new string[] { ... }) block of the Build.cs.
	 *
	 * Reads from the opening '{' to its match, not to the end of the file: the two lists in
	 * this Build.cs are far apart and contain unrelated text, and a naive slice to the next
	 * '}' would either stop early or swallow the other list.
	 */
	static TArray<FString> ModulesInBlock(const FString& Source, const TCHAR* BlockName)
	{
		TArray<FString> Out;

		const int32 NameAt = Source.Find(BlockName, ESearchCase::CaseSensitive);
		if (NameAt == INDEX_NONE) { return Out; }

		const int32 OpenAt = Source.Find(TEXT("{"), ESearchCase::CaseSensitive, ESearchDir::FromStart, NameAt);
		if (OpenAt == INDEX_NONE) { return Out; }

		// ⛔ THE SHAPE CHECK IS WHAT KEEPS THIS PARSER HONEST, and its absence was a silent
		// wrong answer: `Find("{")` takes the NEXT brace ANYWHERE after the block name, so a
		// list written as `PublicDependencyModuleNames.Add("Foo");` would skip to the PRIVATE
		// block's '{' and return the private modules as Public, with "Foo" never seen. The only
		// guard was `Deps.Num() == 0` in total, which stays non-zero. Require the exact shape
		// this Build.cs uses -- AddRange(new string[] { ... }) -- between the name and the
		// brace; anything else yields an empty list, and the caller turns an empty block into an
		// error (RV28 finding 12). `.Add(` lists are NOT parsed; if one is ever introduced the
		// caller's per-block error says so by name instead of returning the wrong block.
		const int32 AddRangeAt = Source.Find(TEXT("AddRange(new string[]"),
			ESearchCase::CaseSensitive, ESearchDir::FromStart, NameAt);
		if (AddRangeAt == INDEX_NONE || AddRangeAt > OpenAt)
		{
			return Out;
		}

		// Brace-count to the matching close. Depth counting is what makes this correct when a
		// list contains a nested brace; neither list here does today, and a parser that breaks
		// when one starts is a parser nobody trusts.
		int32 Depth = 0;
		int32 i = OpenAt;
		for (; i < Source.Len(); ++i)
		{
			if (Source[i] == TEXT('{')) { ++Depth; }
			else if (Source[i] == TEXT('}'))
			{
				--Depth;
				if (Depth == 0) { break; }
			}
		}

		FString Body = Source.Mid(OpenAt + 1, FMath::Max(0, i - OpenAt - 1));

		// Every dependency entry is a bare double-quoted identifier on its own line.
		FString Ident;
		for (int32 c = 0; c <= Body.Len(); ++c)
		{
			const TCHAR Ch = (c < Body.Len()) ? Body[c] : TCHAR(0);
			if (Ch == TEXT('"'))
			{
				FString Token;
				++c;
				while (c < Body.Len() && Body[c] != TEXT('"')) { Token.AppendChar(Body[c]); ++c; }
				// A dependency is a bare identifier: letters, digits and underscore only.
				// That single rule rejects prose (spaces, dots, slashes) as well as any
				// path-shaped string literal, without needing a second test.
				bool bIdentifier = !Token.IsEmpty();
				for (const TCHAR X : Token)
				{
					if (!FChar::IsAlnum(X) && X != TEXT('_')) { bIdentifier = false; break; }
				}
				if (bIdentifier)
				{
					Out.AddUnique(Token);
				}
			}
		}
		return Out;
	}

	/**
	 * Module name -> declared type, for every module UBT could resolve for this project.
	 *
	 * Two sources, because UBT takes a module's type from two different places:
	 *   1. Engine/Source/<Category>/<Name>/ for engine modules, where <Category> IS the type
	 *      (that is the convention UnrealEd.Build.cs's own location relies on -- it lives at
	 *      Source/Editor/, and that is why it throws for a non-editor target).
	 *   2. The "Modules" array of every .uplugin, parsed as JSON, for plugin modules.
	 *      GeometryProcessing.uplugin and Niagara.uplugin are the two that matter here.
	 */
	static void BuildModuleTypeMap(TMap<FString, FString>& OutMap, int32& OutPluginModules)
	{
		OutMap.Reset();
		OutPluginModules = 0;

		// ---- 1. engine modules, by directory category -------------------------------------
		static const TCHAR* Categories[] = { TEXT("Editor"), TEXT("Developer"), TEXT("Runtime") };
		const FString SrcRoot = FPaths::EngineDir() / TEXT("Source");
		for (const TCHAR* Category : Categories)
		{
			const FString CatDir = SrcRoot / Category;
			TArray<FString> Dirs;
			IFileManager::Get().FindFiles(Dirs, *(CatDir / TEXT("*")), /*Files=*/false, /*Directories=*/true);
			for (const FString& D : Dirs)
			{
				// A module's rules file is the authority that it is a module at all.
				if (IFileManager::Get().FileExists(*(CatDir / D / (D + TEXT(".Build.cs")))))
				{
					OutMap.Add(D, Category);
				}
			}
		}

		// ---- 2. plugin modules, from every .uplugin -----------------------------------------
		//
		// ⛔ THIS ENUMERATION IS DELIBERATELY EXPLICIT, AND THE FIRST ATTEMPT AT IT WAS WRONG.
		// v1 used IFileManager::FindFilesRecursive(..., "*.uplugin", true, false) over
		// Engine/Plugins. It returned only the 9 PROJECT plugins and 25 module entries, so 895
		// engine .uplugin files -- including ChaosClothAsset, GeometryProcessing, Niagara and
		// EnhancedInput, which is to say every plugin this module actually depends on -- were
		// never classified. The gate still reported Success: 24/30 resolved, all Runtime-type,
		// with the 6 misses demoted to AddInfo. That is the exact failure this file is written
		// against, one level down: a partially blind instrument reporting green. Unresolved is
		// therefore now a FAILURE (see the gate below), not a note.
		//
		// Why the recursive scan came back nearly empty is not established -- flagged UNVERIFIED
		// rather than guessed at -- so this does not rely on it at all. Instead every plugin
		// directory is enumerated to a BOUNDED depth and its manifest path is CONSTRUCTED from
		// the directory just listed. A path we built ourselves cannot be missed by a wildcard,
		// which is the property that matters.
		TArray<FString> Manifests;
		const FString PluginRoots[] = { FPaths::EngineDir() / TEXT("Plugins"),
			                              FPaths::ProjectDir() / TEXT("Plugins") };
		for (const FString& Root : PluginRoots)
		{
			if (!IFileManager::Get().DirectoryExists(*Root)) { continue; }

			TArray<FString> Level1;
			IFileManager::Get().FindFiles(Level1, *(Root / TEXT("*")), /*Files=*/false, /*Directories=*/true);

			for (const FString& D1 : Level1)
			{
				const FString P1 = Root / D1;
				Manifests.AddUnique(P1 / (D1 + TEXT(".uplugin")));

				TArray<FString> Level2;
				IFileManager::Get().FindFiles(Level2, *(P1 / TEXT("*")), /*Files=*/false, /*Directories=*/true);
				for (const FString& D2 : Level2)
				{
					const FString P2 = P1 / D2;
					Manifests.AddUnique(P2 / (D2 + TEXT(".uplugin")));
				}
			}
		}

		for (const FString& Pf : Manifests)
		{
			if (!IFileManager::Get().FileExists(*Pf)) { continue; }

			FString Text;
			if (!FFileHelper::LoadFileToString(Text, *Pf)) { continue; }

			TSharedPtr<FJsonObject> Root;
			const TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(Text);
			if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid()) { continue; }

			const TArray<TSharedPtr<FJsonValue>>* Modules = nullptr;
			if (!Root->TryGetArrayField(TEXT("Modules"), Modules) || Modules == nullptr) { continue; }

			for (const TSharedPtr<FJsonValue>& V : *Modules)
			{
				const TSharedPtr<FJsonObject> Mo = V.IsValid() ? V->AsObject() : nullptr;
				if (!Mo.IsValid()) { continue; }
				FString Name, Type;
				if (!Mo->TryGetStringField(TEXT("Name"), Name)) { continue; }
				// A plugin module with no explicit Type defaults to Runtime in UBT.
				if (!Mo->TryGetStringField(TEXT("Type"), Type) || Type.IsEmpty()) { Type = TEXT("Runtime"); }
				OutMap.Add(Name, Type);
				++OutPluginModules;
			}
		}
	}

	/**
	 * Last resort for a name the map does not know: probe for its manifest by exact filename,
	 * recursively. Costs one directory walk and is only ever paid by names that already failed,
	 * so it cannot slow the common path -- but it means a plugin nested deeper than the
	 * enumeration above is still classified rather than silently skipped.
	 *
	 * Returns true and fills OutType if found.
	 */
	static bool ProbeUnresolvedModule(const FString& Name, FString& OutType)
	{
		const FString Manifest = Name + TEXT(".uplugin");
		const FString Rules = Name + TEXT(".Build.cs");
		const FString Roots[] = { FPaths::EngineDir() / TEXT("Plugins"),
			                          FPaths::EngineDir() / TEXT("Source"),
			                          FPaths::ProjectDir() / TEXT("Plugins") };

		for (const FString& Root : Roots)
		{
			if (!IFileManager::Get().DirectoryExists(*Root)) { continue; }

			TArray<FString> Found;
			IFileManager::Get().FindFilesRecursive(Found, *Root, *Manifest, /*Files=*/true, /*Directories=*/false);
			if (Found.Num() == 0)
			{
				IFileManager::Get().FindFilesRecursive(Found, *Root, *Rules, /*Files=*/true, /*Directories=*/false);
			}
			if (Found.Num() == 0) { continue; }

			const FString Pf = Found[0];
			FString Text;
			if (!FFileHelper::LoadFileToString(Text, *Pf)) { continue; }

			TSharedPtr<FJsonObject> Root2;
			const TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(Text);
			if (FJsonSerializer::Deserialize(Reader, Root2) && Root2.IsValid())
			{
				const TArray<TSharedPtr<FJsonValue>>* Modules = nullptr;
				if (Root2->TryGetArrayField(TEXT("Modules"), Modules) && Modules != nullptr)
				{
					for (const TSharedPtr<FJsonValue>& V : *Modules)
					{
						const TSharedPtr<FJsonObject> Mo = V.IsValid() ? V->AsObject() : nullptr;
						if (!Mo.IsValid()) { continue; }
						FString N, T;
						if (Mo->TryGetStringField(TEXT("Name"), N) && N == Name)
						{
							OutType = (Mo->TryGetStringField(TEXT("Type"), T) && !T.IsEmpty())
								? T : FString(TEXT("Runtime"));
							return true;
						}
					}
				}
				continue;
			}

			// A bare .Build.cs with no manifest: the directory category is the type.
			const FString Dir = FPaths::GetPath(Pf);
			for (const TCHAR* Cat : { TEXT("Editor"), TEXT("Developer"), TEXT("Runtime") })
			{
				if (Dir.Contains(Cat)) { OutType = Cat; return true; }
			}
		}
		return false;
	}

	/**
	 * Categories a Runtime-type module may not depend on.
	 *
	 * ⛔ THE GATE IS "MUST BE RUNTIME", not "must not be one of three names". It used to return
	 * true only for Editor / Developer / DeveloperTool, so a plugin module declaring Type:
	 * Client, Server, Program or Uncategorized resolved, passed the gate, and was then counted
	 * under the PASS message "every one Runtime-type" -- an overclaim in the one sentence a
	 * reader quotes (RV28 finding 11). Refusing everything that is not Runtime makes that
	 * sentence true by construction, and the synthetic Client control in test 2 proves the
	 * widened gate still has teeth.
	 */
	static bool IsForbiddenType(const FString& Type)
	{
		return Type != TEXT("Runtime");
	}

	/**
	 * Every dependency in the Build.cs, each tagged with the list it came from.
	 *
	 * OutEmptyBlocks names every block that parsed ZERO entries, and the CALLER must treat that
	 * as an error. `Deps.Num() == 0` in total stays non-zero when one of the two lists is
	 * mis-parsed, so a single empty block is exactly the silent partial read this parser has to
	 * refuse (RV28 finding 12).
	 */
	static void CollectAllDependencies(TArray<TPair<FString, FString>>& Out,
		TArray<FString>& OutEmptyBlocks)
	{
		Out.Reset();
		OutEmptyBlocks.Reset();

		const FString BuildCsPath = FPaths::ProjectDir() / kBuildCsRelative;
		FString Raw;
		if (!FFileHelper::LoadFileToString(Raw, *BuildCsPath)) { return; }

		// ORDER MATTERS. See the file header.
		const FString Source = StripBlockComments(Raw);

		for (const TCHAR* Block : kDependencyBlocks)
		{
			const TArray<FString> Modules = ModulesInBlock(Source, Block);
			if (Modules.Num() == 0) { OutEmptyBlocks.Add(Block); }
			for (const FString& M : Modules)
			{
				Out.Emplace(Block, M);
			}
		}
	}

	/**
	 * The gate itself, as a function of a name->type map, so BOTH tests can call it.
	 *
	 * Test 1 runs it over the Build.cs as committed.
	 * Test 2 runs it over a SYNTHETIC list containing UnrealEd, which is what proves the gate
	 * has teeth without needing to edit the Build.cs and rebuild to watch it go red.
	 *
	 * TypeMap is BY REFERENCE and is grown in place by ProbeUnresolvedModule, so a module the
	 * bulk enumeration missed is still classified. Whatever is still unresolved afterwards is
	 * returned in OutUnresolved and the CALLER is required to treat it as a failure. A gate that
	 * cannot classify a dependency cannot vouch for it, and the first version of this file got
	 * that wrong in exactly the way this project has been burned before: it reported Success
	 * while 6 of 30 dependencies -- Chaos, ChaosClothAsset, ChaosClothAssetEngine, DynamicMesh,
	 * EnhancedInput, Niagara, i.e. the whole plugin half -- were never looked at.
	 */
	static TArray<FString> FindForbidden(
		const TArray<TPair<FString, FString>>& Deps,
		TMap<FString, FString>& TypeMap,
		int32& OutResolved,
		TArray<FString>& OutUnresolved)
	{
		TArray<FString> Offenders;
		OutResolved = 0;
		OutUnresolved.Reset();

		for (const TPair<FString, FString>& D : Deps)
		{
			if (!TypeMap.Contains(D.Value))
			{
				FString Probed;
				if (ProbeUnresolvedModule(D.Value, Probed)) { TypeMap.Add(D.Value, Probed); }
			}

			if (const FString* Type = TypeMap.Find(D.Value))
			{
				++OutResolved;
				if (IsForbiddenType(*Type))
				{
					Offenders.Add(FString::Printf(TEXT("%s declares %s (type %s)"),
					                                *D.Key, *D.Value, **Type));
				}
			}
			else
			{
				OutUnresolved.Add(D.Value);
			}
		}
		return Offenders;
	}
}  // namespace GNModuleBoundaryPrivate

// =====================================================================================
// 1. THE GATE. Nothing that is not a Runtime-type module in either dependency list --
//    wider than the original "no Editor/Developer" wording, which let a plugin module
//    declaring Type: Client or Server pass while the PASS line claimed "every one
//    Runtime-type" (RV28 finding 11). Target: exactly the regression that took out the
//    Shipping target on 2026-10-03.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNModuleBoundaryNoEditorDependencyTest,
	"GrandpaNight.Module.NoEditorOnlyDependency",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNModuleBoundaryNoEditorDependencyTest::RunTest(const FString& Parameters)
{
	using namespace GNModuleBoundaryPrivate;

	// ---- prove the instrument can see anything at all -------------------------------------
	// A dependency scan that resolved nothing would report "no Editor modules" for the same
	// reason a stopped clock reports the right time. If the engine tree is not where
	// FPaths::EngineDir() says, say so loudly instead of returning a green lie.
	TMap<FString, FString> TypeMap;
	int32 PluginModules = 0;
	BuildModuleTypeMap(TypeMap, PluginModules);

	if (TypeMap.Num() == 0)
	{
		AddError(FString::Printf(
			TEXT("The module-type map is EMPTY (EngineDir='%s'). This test cannot see any "
			     "module, so it would pass no matter what the Build.cs said. Refusing to "
			     "report a green result from a blind instrument."),
			*FPaths::EngineDir()));
		return false;
	}
	AddInfo(FString::Printf(TEXT("module-type map: %d entries (%d from .uplugin Modules[])"),
	                        TypeMap.Num(), PluginModules));

	// ---- read the Build.cs ----------------------------------------------------------------
	const FString BuildCsPath = FPaths::ProjectDir() / kBuildCsRelative;
	if (!IFileManager::Get().FileExists(*BuildCsPath))
	{
		AddError(FString::Printf(TEXT("Build.cs not found at %s"), *BuildCsPath));
		return false;
	}

	TArray<TPair<FString, FString>> Deps;
	TArray<FString> EmptyBlocks;
	CollectAllDependencies(Deps, EmptyBlocks);

	// ⛔ PER-BLOCK, not only in total. One empty list keeps Deps.Num() non-zero, so a parser
	// that silently skipped the Public block would keep every count and every assertion below
	// green while half the dependency list was never examined -- the exact partial read this
	// test exists to refuse (RV28 finding 12). An empty list means either the block moved, its
	// shape changed away from `AddRange(new string[] { ... })` (`.Add("Foo")` lists are not
	// parsed), or the brace walk failed; all three read the same from here and all three are
	// blind-instrument failures.
	if (EmptyBlocks.Num() > 0)
	{
		AddError(FString::Printf(
			TEXT("%d of %d dependency block(s) parsed ZERO entries (%s). The total count stays "
			     "non-zero when one list is mis-read, so this cannot be caught downstream. "
			     "Either the block moved, or its shape is no longer `AddRange(new string[] "
			     "{ ... })` -- `ModulesInBlock` accepts only that shape."),
			EmptyBlocks.Num(), static_cast<int32>(UE_ARRAY_COUNT(kDependencyBlocks)),
			*FString::Join(EmptyBlocks, TEXT(", "))));
		return false;
	}

	if (Deps.Num() == 0)
	{
		AddError(TEXT("No dependencies parsed out of the Build.cs. Either the file moved or "
		              "the parser stopped matching -- either way this test is now a no-op that "
		              "reports success."));
		return false;
	}
	AddInfo(FString::Printf(TEXT("parsed %d dependencies from %d block(s), none empty"),
	                        Deps.Num(), static_cast<int32>(UE_ARRAY_COUNT(kDependencyBlocks))));

	// ---- the assertion -------------------------------------------------------------------
	int32 Resolved = 0;
	TArray<FString> Unresolved;
	const TArray<FString> Offenders = FindForbidden(Deps, TypeMap, Resolved, Unresolved);

	if (Resolved == 0)
	{
		AddError(TEXT("Zero dependencies resolved against the engine tree. Same blind-instrument "
		              "failure as an empty map; refusing to pass."));
		return false;
	}

	if (Offenders.Num() > 0)
	{
		AddError(FString::Printf(
			TEXT("GrandpaNight is a Runtime module (%s:9) and must not depend on editor-only "
			     "code. An Editor-type module throws BuildException from its ModuleRules for "
			     "any non-editor target (UnrealEd.Build.cs:12-15) BEFORE compilation starts, "
			     "so the Shipping build dies with no compiler diagnostic and no source line. "
			     "%d offender(s):"),
			// ⛔ THE CLEAN FILENAME OF THE ACTUAL .uproject, not `GetBaseFilename(ProjectDir())`.
			// The directory is E:\GNight\, so the old spelling printed "GNight.uproject:9" -- a
			// file that does not exist -- in the one sentence a reader would follow. Measured:
			// NightWithGrandpa.uproject:9 is `"Type": "Runtime",`.
			*FPaths::GetCleanFilename(FPaths::GetProjectFilePath()),
			Offenders.Num()));
		for (const FString& O : Offenders) { AddError(TEXT("  ") + O); }
		return false;
	}

	// ⛔ UNRESOLVED IS A FAILURE, NOT A NOTE. The first version of this test demoted it to
	// AddInfo and still returned true. It "passed" while 6 of 30 dependencies had never been
	// classified -- and those 6 were Chaos, ChaosClothAsset, ChaosClothAssetEngine, DynamicMesh,
	// EnhancedInput and Niagara, i.e. the entire plugin half of the dependency list, including
	// the two modules introduced by the very commit that broke the Shipping target. A gate that
	// cannot classify a dependency cannot promise anything about it, so this goes red instead.
	if (Unresolved.Num() > 0)
	{
		AddError(FString::Printf(
			TEXT("%d of %d dependencies could not be classified to a module type (%s). The gate "
			     "cannot vouch for a module it cannot see, and a green result over unseen "
			     "dependencies is the failure this whole file exists to prevent. Either the "
			     "name is wrong in the Build.cs, or this test needs to learn where that module "
			     "is declared."),
			Unresolved.Num(), Deps.Num(), *FString::Join(Unresolved, TEXT(", "))));
		return false;
	}

	AddInfo(FString::Printf(TEXT("PASS: %d/%d dependencies classified, every one Runtime-type."),
	                        Resolved, Deps.Num()));
	return true;
}

// =====================================================================================
// 2. THE POSITIVE CONTROL. The gate above must FAIL when handed UnrealEd.
//    Target: THE GATE ITSELF. A gate that cannot fail is a count, not a gate -- the standard
//    this project has been held to repeatedly (see the anim-thrash revert, 2018c69, where the
//    only proof that mattered was watching the assertion flip on the old code).
//    This control proves that WITHOUT editing the Build.cs and paying a rebuild to watch it
//    go red, and without the risk of leaving the file broken if that rebuild is interrupted.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNModuleBoundaryGateHasTeethTest,
	"GrandpaNight.Module.GateDetectsUnrealEd",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNModuleBoundaryGateHasTeethTest::RunTest(const FString& Parameters)
{
	using namespace GNModuleBoundaryPrivate;

	TMap<FString, FString> TypeMap;
	int32 PluginModules = 0;
	BuildModuleTypeMap(TypeMap, PluginModules);

	// The classifier must know UnrealEd is an Editor module. If it does not, the gate in test 1
	// is blind to precisely the thing that broke the build, and every green run of test 1 is
	// worthless. Assert this explicitly rather than assuming it.
	const FString* UnrealEdType = TypeMap.Find(TEXT("UnrealEd"));
	if (UnrealEdType == nullptr)
	{
		AddError(TEXT("The classifier does not know what UnrealEd is, so it cannot fail on it. "
		              "Test 1 is blind to the exact regression it exists to catch."));
		return false;
	}
	if (*UnrealEdType != TEXT("Editor"))
	{
		AddError(FString::Printf(TEXT("UnrealEd is classified '%s', expected 'Editor'. The "
		                               "path/category assumption in BuildModuleTypeMap is wrong."),
		                         **UnrealEdType));
		return false;
	}

	// A synthetic dependency list identical in shape to the real one, plus the offender.
	TArray<TPair<FString, FString>> Synthetic;
	Synthetic.Emplace(TEXT("PrivateDependencyModuleNames"), TEXT("Core"));
	Synthetic.Emplace(TEXT("PrivateDependencyModuleNames"), TEXT("UnrealEd"));
	Synthetic.Emplace(TEXT("PrivateDependencyModuleNames"), TEXT("Json"));

	int32 Resolved = 0;
	TArray<FString> Unresolved;
	const TArray<FString> Offenders = FindForbidden(Synthetic, TypeMap, Resolved, Unresolved);

	if (Offenders.Num() != 1)
	{
		AddError(FString::Printf(
			TEXT("Expected exactly 1 offender from a 3-module synthetic list containing "
			     "UnrealEd, got %d. The gate does not discriminate."),
			Offenders.Num()));
		return false;
	}
	if (!Offenders[0].Contains(TEXT("UnrealEd")))
	{
		AddError(FString::Printf(TEXT("The one offender reported was '%s', which is not "
		                               "UnrealEd -- the gate is flagging the wrong thing."),
		                         *Offenders[0]));
		return false;
	}

	// ⛔ THE WIDENED GATE NEEDS ITS OWN CONTROL, AND UnrealEd CANNOT BE IT. UnrealEd is
	// 'Editor', which the OLD three-name list (Editor / Developer / DeveloperTool) also
	// rejected -- so every assertion above stays green under the very gate RV28 finding 11
	// found too narrow. What proves the widening is the set of types the old gate silently
	// cleared: Client, Server and Program among them. Each gets its own synthetic module, so a
	// partial widening (say Client but not ServerOnly) names the type it missed instead of
	// passing on a count. The names are synthetic on purpose: nothing here probes the engine
	// tree, so the control is independent of which plugin types this install happens to ship.
	{
		static const TCHAR* const NonRuntimeTypes[] = {
			TEXT("Client"), TEXT("ClientOnly"), TEXT("Server"), TEXT("ServerOnly"),
			TEXT("Program"), TEXT("Uncategorized"),
		};

		TArray<TPair<FString, FString>> TypeDeps;
		TArray<FString>                 ExpectedTypes;
		for (const TCHAR* Type : NonRuntimeTypes)
		{
			const FString Name = FString::Printf(TEXT("GNSynthetic%sModule"), Type);
			TypeMap.Add(Name, FString(Type));
			TypeDeps.Emplace(TEXT("PrivateDependencyModuleNames"), Name);
			ExpectedTypes.Add(Name);
		}

		int32 TypeResolved = 0;
		TArray<FString> TypeUnresolved;
		const TArray<FString> TypeOffenders =
			FindForbidden(TypeDeps, TypeMap, TypeResolved, TypeUnresolved);

		for (const FString& Expected : ExpectedTypes)
		{
			const bool bNamed = TypeOffenders.ContainsByPredicate(
				[&Expected](const FString& O) { return O.Contains(Expected); });
			if (!bNamed)
			{
				AddError(FString::Printf(
					TEXT("A synthetic module of a non-Runtime type was NOT flagged (%s). The gate "
					     "is still narrower than 'must be Runtime', so it can still clear a plugin "
					     "module declaring a type it does not name -- which is exactly RV28 "
					     "finding 11. Offenders reported: [%s]."),
					*Expected, *FString::Join(TypeOffenders, TEXT("; "))));
				return false;
			}
		}
		if (TypeOffenders.Num() != ExpectedTypes.Num())
		{
			AddError(FString::Printf(
				TEXT("The gate reported %d offender(s) for %d non-Runtime types; each synthetic "
				     "module must be flagged exactly once, so the count itself is a failure."),
				TypeOffenders.Num(), ExpectedTypes.Num()));
			return false;
		}
	}

	AddInfo(FString::Printf(TEXT("PASS: gate flags UnrealEd (%s), clears Core and Json, and "
	                            "flags every non-Runtime type tried (Client, ClientOnly, Server, "
	                            "ServerOnly, Program, Uncategorized)."),
	                        **UnrealEdType));
	return true;
}

#endif  // WITH_DEV_AUTOMATION_TESTS