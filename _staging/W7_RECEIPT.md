{
 "wave": "W7",
 "date": "2026-10-05/06",
 "built_at": "2026-10-06T01:46:45",
 "job1_cs03_dawn": {
  "verdict": "DONE -- the frozen yaw is gone and the shot is a tracking shot",
  "root_cause": "author_cutscenes.py gave CS_03_Dawn a subject_path of THREE IDENTICAL points (700,700,348.2), so _look_at returned the same (pitch,yaw) for all four keys and the asset carried yaw +90.00 four times. The PIE receipt confirmed 90.00 on all 32 sampled frames while he walked 733 cm to (42,1024.5). CS_01_Gate and CS_02_Factory both got a path WITH the walk, which is why their yaw tracked.",
  "remedy": "the IDENTICAL remedy, not a second idea: give the shot the antagonist's MEASURED walk and let _look_at derive the aim. Plus one extra key ON the walk's arc apex, because a straight yaw interpolated across frames 220..329 cuts the corner of an arc that runs (427.8,999.4) -> (244.8,1200.6) -> (42,1024.5).",
  "certified_offline_authored_path": {
   "in_frame": "4965/4965",
   "worst_off_axis_deg": 9.95,
   "margin_to_half_fov_deg": 27.55,
   "half_fov_deg": 37.5,
   "distinct_positions": 15,
   "yaw_span_deg": 9.96
  },
  "realised_in_pie": {
   "map_assert_all_three_agree": true,
   "pie_world": "L_HomeDawn",
   "cine_frames": 32,
   "yaw_min": 134.3,
   "yaw_max": 144.1,
   "yaw_span": 9.8,
   "yaw_was_before": 90.0,
   "worst_cone_deg": 29.5,
   "worst_cone_at": {
    "n": 31,
    "t": 28.53
   },
   "frames_with_cone_below_37_5": 32,
   "per_frame": [
    {
     "n": 0,
     "t": 11.67,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      624.0,
      1197.0,
      348.2
     ],
     "cone_deg": 13.94,
     "dist_m": 12.73,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_000.png"
    },
    {
     "n": 0,
     "t": 11.26,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      624.0,
      1197.0,
      348.2
     ],
     "cone_deg": 13.94,
     "dist_m": 12.73,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_000.png"
    },
    {
     "n": 0,
     "t": 10.85,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      624.0,
      1197.0,
      348.2
     ],
     "cone_deg": 13.94,
     "dist_m": 12.73,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_000.png"
    },
    {
     "n": 0,
     "t": 10.43,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      624.0,
      1197.0,
      348.2
     ],
     "cone_deg": 13.94,
     "dist_m": 12.73,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_000.png"
    },
    {
     "n": 0,
     "t": 10.11,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      624.0,
      1197.0,
      348.2
     ],
     "cone_deg": 13.94,
     "dist_m": 12.73,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_000.png"
    },
    {
     "n": 5,
     "t": 13.14,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      563.1,
      1175.3,
      348.2
     ],
     "cone_deg": 11.17,
     "dist_m": 12.89,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_005.png"
    },
    {
     "n": 6,
     "t": 14.2,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      499.1,
      1152.4,
      348.2
     ],
     "cone_deg": 8.35,
     "dist_m": 13.08,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_006.png"
    },
    {
     "n": 7,
     "t": 15.04,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      435.1,
      1129.5,
      348.2
     ],
     "cone_deg": 5.67,
     "dist_m": 13.31,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_007.png"
    },
    {
     "n": 8,
     "t": 15.79,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      371.0,
      1106.6,
      348.2
     ],
     "cone_deg": 3.25,
     "dist_m": 13.57,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_008.png"
    },
    {
     "n": 9,
     "t": 16.42,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      371.0,
      1106.6,
      348.2
     ],
     "cone_deg": 3.25,
     "dist_m": 13.57,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_009.png"
    },
    {
     "n": 10,
     "t": 16.96,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      429.7,
      1133.8,
      348.2
     ],
     "cone_deg": 5.62,
     "dist_m": 13.38,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_010.png"
    },
    {
     "n": 11,
     "t": 17.52,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      491.4,
      1162.3,
      348.2
     ],
     "cone_deg": 8.35,
     "dist_m": 13.21,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_011.png"
    },
    {
     "n": 12,
     "t": 18.04,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      553.1,
      1190.9,
      348.2
     ],
     "cone_deg": 11.21,
     "dist_m": 13.07,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_012.png"
    },
    {
     "n": 13,
     "t": 18.64,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      553.1,
      1190.9,
      348.2
     ],
     "cone_deg": 11.21,
     "dist_m": 13.07,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_013.png"
    },
    {
     "n": 14,
     "t": 19.17,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.0,
     "pitch": -4.6,
     "threat": [
      553.1,
      1190.9,
      348.2
     ],
     "cone_deg": 11.21,
     "dist_m": 13.07,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_014.png"
    },
    {
     "n": 15,
     "t": 19.68,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 135.9,
     "pitch": -4.5,
     "threat": [
      617.3,
      1198.2,
      348.2
     ],
     "cone_deg": 13.61,
     "dist_m": 12.78,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_015.png"
    },
    {
     "n": 16,
     "t": 20.2,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 135.9,
     "pitch": -4.4,
     "threat": [
      684.9,
      1205.8,
      348.2
     ],
     "cone_deg": 16.39,
     "dist_m": 12.5,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_016.png"
    },
    {
     "n": 17,
     "t": 20.76,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 135.8,
     "pitch": -4.3,
     "threat": [
      752.4,
      1213.5,
      348.2
     ],
     "cone_deg": 19.19,
     "dist_m": 12.25,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_017.png"
    },
    {
     "n": 18,
     "t": 21.29,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 135.7,
     "pitch": -4.2,
     "threat": [
      752.4,
      1213.5,
      348.2
     ],
     "cone_deg": 19.09,
     "dist_m": 12.25,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_018.png"
    },
    {
     "n": 19,
     "t": 21.83,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 135.6,
     "pitch": -4.1,
     "threat": [
      752.4,
      1213.5,
      348.2
     ],
     "cone_deg": 18.99,
     "dist_m": 12.25,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_019.png"
    },
    {
     "n": 20,
     "t": 22.42,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 135.4,
     "pitch": -3.9,
     "threat": [
      757.5,
      1149.1,
      348.2
     ],
     "cone_deg": 17.58,
     "dist_m": 11.65,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_020.png"
    },
    {
     "n": 21,
     "t": 23.04,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 135.2,
     "pitch": -3.6,
     "threat": [
      762.9,
      1081.3,
      348.2
     ],
     "cone_deg": 15.98,
     "dist_m": 11.03,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_021.png"
    },
    {
     "n": 22,
     "t": 23.62,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 135.0,
     "pitch": -3.3,
     "threat": [
      768.3,
      1013.5,
      348.2
     ],
     "cone_deg": 14.22,
     "dist_m": 10.42,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_022.png"
    },
    {
     "n": 23,
     "t": 24.18,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 134.7,
     "pitch": -3.1,
     "threat": [
      768.3,
      1013.5,
      348.2
     ],
     "cone_deg": 13.93,
     "dist_m": 10.42,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_023.png"
    },
    {
     "n": 24,
     "t": 24.7,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 134.5,
     "pitch": -2.8,
     "threat": [
      768.3,
      1013.5,
      348.2
     ],
     "cone_deg": 13.75,
     "dist_m": 10.42,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_024.png"
    },
    {
     "n": 25,
     "t": 25.29,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 134.4,
     "pitch": -2.7,
     "threat": [
      770.6,
      1078.1,
      348.2
     ],
     "cone_deg": 15.47,
     "dist_m": 10.97,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_025.png"
    },
    {
     "n": 26,
     "t": 25.81,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 134.3,
     "pitch": -2.5,
     "threat": [
      773.0,
      1146.0,
      348.2
     ],
     "cone_deg": 17.11,
     "dist_m": 11.55,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_026.png"
    },
    {
     "n": 27,
     "t": 26.36,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 134.8,
     "pitch": -2.5,
     "threat": [
      775.4,
      1214.0,
      348.2
     ],
     "cone_deg": 19.17,
     "dist_m": 12.15,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_027.png"
    },
    {
     "n": 28,
     "t": 26.95,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 136.8,
     "pitch": -2.5,
     "threat": [
      775.4,
      1214.0,
      348.2
     ],
     "cone_deg": 21.16,
     "dist_m": 12.15,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_028.png"
    },
    {
     "n": 29,
     "t": 27.45,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 139.7,
     "pitch": -2.5,
     "threat": [
      808.6,
      1158.5,
      348.2
     ],
     "cone_deg": 24.36,
     "dist_m": 11.51,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_029.png"
    },
    {
     "n": 30,
     "t": 27.98,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 142.4,
     "pitch": -2.5,
     "threat": [
      843.5,
      1100.2,
      348.2
     ],
     "cone_deg": 27.41,
     "dist_m": 10.83,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_030.png"
    },
    {
     "n": 31,
     "t": 28.53,
     "cam": [
      1300.0,
      120.0,
      415.0
     ],
     "yaw": 144.1,
     "pitch": -2.5,
     "threat": [
      878.4,
      1041.8,
      348.2
     ],
     "cone_deg": 29.5,
     "dist_m": 10.16,
     "shot": "L_HomeDawn_CS_03_Dawn_cut_031.png"
    }
   ]
  },
  "honest_limit": "the certification is against the AUTHORED path and the AI did not walk it. Tonight's route was a different one again (x 371..878, y 1006..1214), so the REALISED worst is 29.50 deg, not the certified 9.95. Both numbers are reported because quoting only the certified one would repeat the exact over-statement this job was opened to fix.",
  "images_looked_at": [
   "w7_pie/L_HomeDawn_CS_03_Dawn_cut_000.png  -- SUBJECT PRESENT: a tall pale spindly endoskeleton shape, ~20% across frame, ~300 px of 720 tall, dawn-lit against flat bands",
   "w7_pie/L_HomeDawn_CS_03_Dawn_cut_017.png  -- subject present but riding the LEFT BORDER, a sliver at x 0..60 px, at a recorded cone of 19.19 deg",
   "w7_pie/L_HomeDawn_CS_03_Dawn_cut_031.png  -- EMPTY. Not bands: an exterior ROOF deck with a roof-monitor railing and the facade window below, i.e. the roof is genuinely between the lens and him at the worst cone of the cut"
  ],
  "line_of_sight_established_by_render": "w7_scout/ holds 9 editor renders. The three that matter are vantage (1300,120,415) aimed at the hold, the arc apex and the far end of the walk; I opened all three and all show OPEN FLOOR and furniture, not a wall filling frame. The old vantage (700,150,415) aimed at the apex also shows open floor, which is why the prior run's empty frames are NOT explained by occlusion at that position.",
  "asset_written": {
   "CS_01_Gate": "18937 B, sha DCB9585F8DD234C8",
   "CS_02_Factory": "19080 B, sha ED939152DEF78C93",
   "CS_03_Dawn": "19269 B, sha 5ECCDFF4200C9617 (was 19053 B / EAE660BCE2F747D3)",
   "mtime_advanced": true
  }
 },
 "job2_cloth_bind": {
  "verdict": "BLOCKED -- measured, not assumed. Nothing was written.",
  "blocker": "USkeletalMesh has 3 sections in LOD 0 and ALL THREE carry geometry (463,536 / 14,824 / 4,868 triangles). UChaosClothAssetSKMClothingAsset::BindToSkeletalMesh binds the cloth asset TO AN EXISTING SECTION and does not add one, so every available section would hand its geometry to the cloth solver and the character would render as cloth.",
  "section_table": "[0 mat=0 tris=463536 verts=360497] [1 mat=1 tris=14824 verts=9131] [2 mat=2 tris=4868 verts=2430] ",
  "cloth_asset_is_valid": {
   "num_simulation_models": 1,
   "sim_verts": 4586,
   "weight_maps": 3,
   "render_data_valid": 1,
   "sim_data_valid": 1,
   "note": "the garment is complete; only the host section is missing"
  },
  "the_binding_code_is_built": "BindClothAssetToSection and CensusClothBinding are implemented in Source/GrandpaNight/GNClothCollectionAuthor.cpp and link; the python driver reaches them and the census returns real per-section numbers.",
  "three_engine_facts_that_refuted_the_brief": [
   "UChaosClothAsset does NOT derive from UClothingAssetBase -- UChaosClothAssetBase derives from USkinnedAsset (ClothAssetBase.h:45-49), so the obvious SetMeshClothingAssets({Cloth}) does not compile (C2440).",
   "What goes in the array is a WRAPPER, UChaosClothAssetSKMClothingAsset (ClothAssetSKMClothingAsset.h:18), whose outer MUST be the mesh (ensure at ClothAssetSKMClothingAsset.cpp:8).",
   "MeshLodIndex must EQUAL AssetLodIndex (ensure at ClothAssetSKMClothingAsset.cpp:13), which was not in the brief."
  ],
  "next_step_required": "add a 4th section to GN_Grandpa LOD 0 carrying the cloak geometry, then bind section 3. That is mesh authoring, not binding, and it changes the character, so it is not this job's call.",
  "bp_threat_unchanged": true,
  "mesh_changed": false,
  "option3_investigation": {
   "requested": "add a 4th section to GN_Grandpa LOD 0 and bind section 3, then verify visually",
   "verdict": "NOT VIABLE as stated -- an added section would bind and render NOTHING",
   "why": [
    "ClothAssetSKMClothingAsset.cpp:390-406 copies the deformer mapping only when the section vertex count EQUALS the cloth asset render section vertex count AND every position matches. An empty section has 0 vertices, so no mapping is copied.",
    "ClothAssetSKMClothingAsset.cpp:428-470 has a fallback that COMPUTES the mapping from SkelMeshSection.SoftVertices -- so the section must still carry real geometry, not be empty.",
    "Epic's own panel wording ('Apply Clothing Asset - Select a clothing asset to apply to the selected section') is consistent with that: Apply assigns the guid to a section that ALREADY carries the garment geometry. It does not create geometry.",
    "A Dataflow ImportGarment node would be the authoring route, but a sweep of every header under Engine/Plugins and Engine/Source/Runtime for ImportGarment|GarmentMeshNode|ImportClothMesh returns ZERO hits on this build, so that route is not available either."
   ],
   "what_is_actually_required": "GN_Grandpa LOD 0 needs a section whose vertices are the cloak render mesh (4,586 verts), added through the mesh IMPORT path -- the character re-imported with the cloak as a 4th material chunk, or the cloak imported into the character mesh. That is character art authoring, not binding.",
   "why_not_hand_assembled": "FSkeletalMeshLODModel exposes Sections, IndexBuffer, UserSectionsData, ActiveBoneIndices, RequiredBones, SkinWeightProfiles, MeshToImportVertexMap and VertexAttributes as public members, so it IS expressible in C++ -- but it means writing 4,586 FSoftSkinVertex (position, tangent X and Z, bone indices AND weights), the index buffer with correct BaseVertexIndex/BaseIndex offsets, per-section metadata, bone maps, required/active bones and a material slot into the source model of a 77,400,936-byte character, then rebuilding and invalidating the DDC key. Getting BaseVertexIndex wrong corrupts every section after it.",
   "state_left_behind": "NOTHING. GN_Grandpa is unchanged (77,400,936 B, mtime 2026-09-14 23:04:55) and BP_Threat is unchanged. No empty section was added, because an empty section would have produced exactly the failure this stage exists to prevent: a binding that GetSectionClothingAsset resolves and that renders nothing.",
   "backup_available": "_staging/w7_backup/GN_Grandpa.uasset (77,400,936 B, sha 099563D993EF029F...)"
  }
 },
 "job3_build_and_suites": {
  "editor": {
   "result": "Succeeded",
   "dll_bytes": 4188160,
   "dll_mtime": "2026-10-06 00:47:13",
   "note": "advanced from 4152320 B / 2026-10-05 20:48:59, so the rebuild was real and not a Copy-Item mtime skip"
  },
  "shipping": {
   "result": "Succeeded",
   "exe_bytes": 180814336,
   "exe_mtime": "2026-10-06 00:45:27"
  },
  "nullrhi": {
   "found": 219,
   "completed": 219,
   "missing": 0,
   "success": 218,
   "fail": 1,
   "engine_saw_filter": "GrandpaNight+NightWithGrandpa",
   "failing_test": "NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels",
   "baseline_match": "219/219/218/1 -- EXACT MATCH, no collateral flip"
  },
  "rhi": {
   "found": 225,
   "completed": 225,
   "missing": 0,
   "success": 224,
   "fail": 1,
   "engine_saw_filter": "GrandpaNight+NightWithGrandpa",
   "render_tests_present": 7,
   "nullrhi_render_tests_present": 1,
   "failing_test": "NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels",
   "baseline_match": "225/225/224/1 -- EXACT MATCH, no collateral flip"
  },
  "the_one_failure_is_red_on_purpose": "GNChaseTests.cpp:1924. NOT FIXED, per the brief."
 },
 "bp_threat_sha256_end_of_wave": "109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D",
 "bp_threat_bytes": 77735,
 "bp_threat_verdict": "UNCHANGED -- identical at the start and the end of the wave",
 "commit": {
  "instruction": "commit everything (owner instruction, this wave)",
  "at": "2026-10-06T09:15:33"
 },
 "correction_2026-10-06": {
  "appended_at": "2026-10-06T09:55:30",
  "why_this_block_exists": "The job1_cs03_dawn block above reports 'worst 29.50 deg, 32/32 in frustum' for CS_03_Dawn. That was judged against SHOT_HALF_FOV_H = 37.5, and 37.5 is WRONG. It was inherited from the prior receipts' cine_fov field without being measured, which is the exact failure this project documents: an inherited number nobody measured is worse than no number, because it reads as a measurement. Commit 2323b5c (wave 10) measured the real frame at 17.7 deg horizontal half-angle and corrected the constant. This block records what survives that correction and what does not.",
  "what_survives": {
   "the_frozen_yaw_fix": "YES, and this is the substance of the job. Camera yaw spanned 134.30..144.10 (9.80 deg) across the 32 sampled frames, against a yaw frozen at exactly 90.00 on every frame before. Measured in PIE and reproducible from _staging/w7_pie_BEFORE_w10/result_L_HomeDawn.json.",
   "the_certified_authored_path": "YES. The authored path certifies at 4965/4965 in-frame with worst off-axis 9.95 deg, and 9.95 < 17.7, so the certified claim still holds under the corrected FOV."
  },
  "what_does_not_survive": {
   "the_realised_in_frame_claim": "NO. The realised worst cone of 29.50 deg is 11.80 deg OUTSIDE a 17.7 deg half-FOV. The subject therefore left the frame for the back third of that night, and '32/32 in frustum' was true only against the wrong constant. The frames that show this were opened and looked at: cut_017 has him as a sliver against the left border and cut_031 is empty, showing an exterior roof deck with a roof-monitor railing between the lens and him.",
   "the_verdict_word": "'DONE' was too strong. The remedy was applied correctly and the frozen yaw is genuinely fixed, but the shot does not hold the subject for a whole cut on a night whose route differs from the authored one."
  },
  "the_deeper_defect_w10_named": "Commit 2323b5c: 'the dawn shot panned toward a path no measurement supports'. The authored subject_path interpolates the walk, and its frames after 220 were SPREAD uniformly across 220..329 because the receipt's own time column is not monotone and cannot place a key. That spreading is stated as an assumption in the script and was correct to state, but the aim DERIVED from it is only as good as the assumption, and the assumption has no measurement behind it. The certified 9.95 deg is therefore a statement about a path, not about the antagonist.",
  "evidence_integrity_note": "The file this receipt cites, _staging/w7_pie/result_L_HomeDawn.json, NO LONGER holds this run's data. It now reads worst 15.66 deg with a yaw span of exactly 0.00 -- a frozen yaw, the defect signature -- because a later wave overwrote it. The numbers above are reproducible from _staging/w7_pie_BEFORE_w10/result_L_HomeDawn.json, which holds worst 29.50 deg at n=31 and yaw span 9.80. Anyone re-deriving this receipt from the current file will get different numbers and should be told why.",
  "what_would_actually_fix_it": "Not more standoff and not a wider cone. The antagonist's route is not reproducible across nights, so a fixed aim fitted to one night's path cannot hold a different one. What the geometry allows is stated in the script's own envelope figures: the observed routes span x 42..1283 of a 14 x 11 m court, and no vantage inside that court contains all of them while keeping him legible. Closing this needs either a real per-frame look-at at runtime (the brief forbade view-target code) or a level whose geometry admits a vantage that contains the observed envelope."
 }
}