# W9 JOB 2 surgery: relocate the UserSectionsData write from AFTER BindToSkeletalMesh
# to BEFORE it.
#
# WHY: FScopedSkeletalMeshPostEditChange (declared ClothAssetSKMClothingAsset.cpp:271)
# fires PostEditChange in its DESTRUCTOR (SkeletalMeshTypes.h:271-275), which runs while
# BindToSkeletalMesh is still on the stack. That reaches
# FSkeletalMeshLODModel::SyncronizeUserSectionsDataArray and copies UserSectionsData OVER
# the section BindToSkeletalMesh just wrote. So reading the section after the bind returns
# a zero guid -- measured: "the section's ClothingData.AssetGuid is not a valid FGuid".
# Writing userdata FIRST makes that same sync propagate the binding FORWARD instead.
$path = 'E:\GNight\Source\GrandpaNight\GNClothCollectionAuthor.cpp'
$L = [System.IO.File]::ReadAllLines($path)
Write-Output "before: $($L.Count) lines"

# 1-based: delete 3948..4065 (the whole [6b] block plus its trailing blank line).
$delStart = 3948; $delEnd = 4065
$bindLine = 3916   # '// ---- [6] the bind...' 1-based

if ($L[$delStart - 1] -notmatch '\[6b\]') { throw "line $delStart is not the [6b] marker" }
if ($L[$delEnd - 1] -ne '') { throw "line $delEnd is not the trailing blank" }
if ($L[$bindLine - 1] -notmatch '\[6\] the bind') { throw "line $bindLine is not the [6] marker" }

$block56b = @'
	// ---- [5b] UserSectionsData -- THE WRITE THAT ACTUALLY PERSISTS, AND IT MUST COME FIRST ----
	//
	// ⛔ THIS IS THE THIRD WRITE, AND IT IS THE ONE THE FIRST TWO ATTEMPTS WERE MISSING.
	// A prior run of this function reached [6] successfully -- clothing_array 0->1,
	// BindToSkeletalMesh returned TRUE -- and then GetSectionClothingAsset(0,2) came back
	// NULL, which is why the binder refused to save. That refusal was CORRECT: the write
	// was incomplete. The missing state is a SECOND copy of the binding.
	//
	// ⛔ WHY THERE ARE TWO COPIES, AND WHY ONLY ONE OF THEM COUNTS.
	//   * FSkeletalMeshLODModel::Sections[i]            (FSkelMeshSection)             -- a CACHE
	//   * FSkeletalMeshLODModel::UserSectionsData[Key]  (FSkelMeshSourceSectionUserData) -- the TRUTH
	// The copy runs ONE WAY. FSkeletalMeshLODModel::SyncronizeUserSectionsDataArray
	// (SkeletalMeshLODModel.cpp:1207) does, at :1220-1222,
	//
	//     Section.CorrespondClothAssetIndex  = SectionUserData.CorrespondClothAssetIndex;
	//     Section.ClothingData.AssetGuid     = SectionUserData.ClothingData.AssetGuid;
	//     Section.ClothingData.AssetLodIndex = SectionUserData.ClothingData.AssetLodIndex;
	//
	// userdata -> section. The only reverse copy is the bResetNonUsedSection branch at
	// :1226-1248, which the comment at :1225 restricts to a RE-IMPORT ("Reset normally
	// happen when we re-import a skeletalmesh ... we never want to reset this when we build").
	//
	// ⛔ AND THAT SYNC RUNS *INSIDE* BindToSkeletalMesh, WHICH IS WHY ORDER IS EVERYTHING.
	// ClothAssetSKMClothingAsset.cpp:271 opens
	//     FScopedSkeletalMeshPostEditChange SkeletalMeshPostEditChange(SkeletalMesh);
	// and that helper's DESTRUCTOR is what triggers the post-edit change
	// (SkeletalMeshTypes.h:271-275: "This destructor decrement the skeletal mesh
	// PostEditChangeStackCounter. If the stack counter is zero after the decrement, the
	// skeletal mesh PostEditChange will be call. The component will also be register to the
	// world and there render data resources will be rebuild."). The scope closes while
	// BindToSkeletalMesh is STILL ON THE STACK, i.e. BEFORE it returns to this function.
	//
	// So the previous attempt's timeline was, measured rather than assumed:
	//     :286  BindToSkeletalMesh writes Sections[2].ClothingData.AssetGuid = <valid>
	//     ...   scope exit -> PostEditChange -> SyncronizeUserSectionsDataArray
	//     ...   -> Sections[2] OVERWRITTEN with UserSectionsData's still-zero guid
	//     (returns true anyway -- the guid assignment is on the no-early-return path)
	//     Mesh->Build() -> BuildLODModel (SkeletalMesh.cpp:6948) takes the `else` branch for a
	//        legacy imported model and syncs AGAIN (:6971)
	//     FSkeletalMeshLODRenderData copies Section -> RenderSection (:420)
	//     GetSectionClothingAsset reads it and `if (ClothingAssetGuid.IsValid())`
	//        (SkeletalMesh.cpp:964) is FALSE for a zero guid -> nullptr.
	//
	// MEASURED CONFIRMATION of the clobber: this function's own guard, reading the section
	// AFTER a successful bind, reported
	//     "the section's ClothingData.AssetGuid is not a valid FGuid after BindToSkeletalMesh"
	// while Binding->GetAssetGuid() is valid -- the wrapper's ctor assigns it
	// (ClothAssetSKMClothingAsset.cpp:129 `UClothingAssetBase::AssetGuid = FGuid::NewGuid();`
	// under `if (!IsTemplate())`). The guid is born valid and arrives at this line invalid, so
	// something between the two rewrote it. That something is the scope-exit sync above.
	//
	// WRITING IT FIRST IS THEREFORE THE FIX, not a workaround: it hands the sync something
	// correct to propagate FORWARD into Sections, so :286 and the scope-exit sync agree
	// instead of fighting.
	//
	// Epic's own UNBIND path writes all three of these fields
	// (ClothAssetSKMClothingAsset.cpp:63-66) and its post-bind path mirrors the section back up
	// (:103-104), so this state is not an invention -- it is the half of Epic's own pair that
	// BindToSkeletalMesh leaves to its caller.
	{
		FSkeletalMeshLODModel& LODModel = Imported->LODModels[MeshLodIndex];
		const FSkelMeshSection& Section = LODModel.Sections[SectionIndex];
		const FGuid WrapperGuid = Binding->GetAssetGuid();

		if (!WrapperGuid.IsValid())
		{
			// Cannot happen through NewObject: the ctor assigns it unless the object is a
			// template (ClothAssetSKMClothingAsset.cpp:127-130). Asserted rather than assumed,
			// because a zero guid here is the exact value GetSectionClothingAsset rejects, and
			// persisting it would write a binding that provably cannot resolve.
			Fail(R, TEXT("the wrapper's GetAssetGuid() is not a valid FGuid, so there is nothing to "
			             "record in UserSectionsData. UChaosClothAssetSKMClothingAsset's constructor "
			             "assigns it unless the object is a template "
			             "(ClothAssetSKMClothingAsset.cpp:127-130), so this means the wrapper is a CDO "
			             "or the ctor did not run."));
			Failures = R.Failures;
			return R;
		}

		// The key is OriginalDataSectionIndex, NOT SectionIndex. UserSectionsData is a map keyed
		// by the ORIGINAL imported section, because bone chunking makes its size differ from
		// Sections (SkeletalMeshLODModel.h:301-303: "the key (int32) is the original imported
		// section data, because of BONE chunk the size of this array is not the same as the
		// Sections array. Use the section's OriginalDataSectionIndex to index it"). Epic indexes
		// it by that same field (ClothAssetSKMClothingAsset.cpp:59, :63), so indexing by
		// SectionIndex would write a different entry on any bone-chunked mesh.
		FSkelMeshSourceSectionUserData& UserData =
			FSkelMeshSourceSectionUserData::GetSourceSectionUserData(LODModel.UserSectionsData, Section);
		UserData.ClothingData.AssetGuid = WrapperGuid;
		UserData.ClothingData.AssetLodIndex = ClothLodIndex;
		UserData.CorrespondClothAssetIndex = static_cast<int16>(AssetIndex);

		TMap<FString, float> N;
		N.Add(TEXT("original_data_section_index"), float(Section.OriginalDataSectionIndex));
		N.Add(TEXT("asset_guid_valid"), WrapperGuid.IsValid() ? 1.0f : 0.0f);
		N.Add(TEXT("asset_lod_index"), float(ClothLodIndex));
		N.Add(TEXT("correspond_cloth_asset_index"), float(AssetIndex));
		Pass(R, TEXT("user_sections_data"), N, FString::Printf(
			TEXT("UserSectionsData[OriginalDataSectionIndex=%d] <- guid=%s asset_lod=%d correspond_index=%d "
			     "(written BEFORE BindToSkeletalMesh so its scope-exit PostEditChange propagates it forward)"),
			Section.OriginalDataSectionIndex, *WrapperGuid.ToString(), ClothLodIndex, AssetIndex));
	}

'@ -split "`r?`n"

$out = New-Object System.Collections.Generic.List[string]
# Part A: lines 1..(bindLine-1)  -> the array stage [5], which ends right before [6]
for ($i = 0; $i -lt ($bindLine - 1); $i++) { $out.Add($L[$i]) }
# The new [5b] block, minus the trailing empty line the here-string split adds.
$blk = $block56b
if ($blk.Count -gt 0 -and $blk[$blk.Count - 1] -eq '') { $blk = $blk[0..($blk.Count - 2)] }
foreach ($b in $blk) { $out.Add($b) }
# Part B: lines bindLine..(delStart-1) -> the [6] bind block, preserved verbatim
for ($i = ($bindLine - 1); $i -lt ($delStart - 1); $i++) { $out.Add($L[$i]) }
# Part C: lines (delEnd+1)..end -> [7] onwards; the [6b] block is dropped.
for ($i = $delEnd; $i -lt $L.Count; $i++) { $out.Add($L[$i]) }

[System.IO.File]::WriteAllLines($path, $out)
Write-Output "after : $($out.Count) lines"