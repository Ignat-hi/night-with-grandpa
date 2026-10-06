import json, os, time

p = r"_staging/W7_RECEIPT.md"
d = json.load(open(p, encoding="utf-8"))

d["job2_cloth_bind"]["option3_investigation"] = {
    "requested": "add a 4th section to GN_Grandpa LOD 0 and bind section 3, then verify visually",
    "verdict": "NOT VIABLE as stated -- an added section would bind and render NOTHING",
    "why": [
        "ClothAssetSKMClothingAsset.cpp:390-406 copies the deformer mapping only when the "
        "section vertex count EQUALS the cloth asset render section vertex count AND every "
        "position matches. An empty section has 0 vertices, so no mapping is copied.",
        "ClothAssetSKMClothingAsset.cpp:428-470 has a fallback that COMPUTES the mapping from "
        "SkelMeshSection.SoftVertices -- so the section must still carry real geometry, not be empty.",
        "Epic's own panel wording ('Apply Clothing Asset - Select a clothing asset to apply to "
        "the selected section') is consistent with that: Apply assigns the guid to a section "
        "that ALREADY carries the garment geometry. It does not create geometry.",
        "A Dataflow ImportGarment node would be the authoring route, but a sweep of every header "
        "under Engine/Plugins and Engine/Source/Runtime for ImportGarment|GarmentMeshNode|"
        "ImportClothMesh returns ZERO hits on this build, so that route is not available either.",
    ],
    "what_is_actually_required": (
        "GN_Grandpa LOD 0 needs a section whose vertices are the cloak render mesh (4,586 verts), "
        "added through the mesh IMPORT path -- the character re-imported with the cloak as a 4th "
        "material chunk, or the cloak imported into the character mesh. That is character art "
        "authoring, not binding."),
    "why_not_hand_assembled": (
        "FSkeletalMeshLODModel exposes Sections, IndexBuffer, UserSectionsData, ActiveBoneIndices, "
        "RequiredBones, SkinWeightProfiles, MeshToImportVertexMap and VertexAttributes as public "
        "members, so it IS expressible in C++ -- but it means writing 4,586 FSoftSkinVertex "
        "(position, tangent X and Z, bone indices AND weights), the index buffer with correct "
        "BaseVertexIndex/BaseIndex offsets, per-section metadata, bone maps, required/active bones "
        "and a material slot into the source model of a 77,400,936-byte character, then rebuilding "
        "and invalidating the DDC key. Getting BaseVertexIndex wrong corrupts every section after it."),
    "state_left_behind": (
        "NOTHING. GN_Grandpa is unchanged (77,400,936 B, mtime 2026-09-14 23:04:55) and BP_Threat "
        "is unchanged. No empty section was added, because an empty section would have produced "
        "exactly the failure this stage exists to prevent: a binding that "
        "GetSectionClothingAsset resolves and that renders nothing."),
    "backup_available": "_staging/w7_backup/GN_Grandpa.uasset (77,400,936 B, sha 099563D993EF029F...)",
}

d["commit"] = {
    "instruction": "commit everything (owner instruction, this wave)",
    "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
}

json.dump(d, open(p, "w", encoding="utf-8"), indent=1)
print("receipt updated with the option-3 investigation")
print("mesh on disk still:", os.path.getsize(r"Content/GN_Character/GN_Grandpa.uasset"), "B")
