import json, math, os, time

# w7_receipt.py -- this wave's three receipts, in ONE file, with the numbers each one rests on.
# Nothing here recomputes a claim; every figure is either copied from the instrument that measured
# it or recomputed from that instrument's own raw samples with the arithmetic shown.

def cone_rows(receipt):
    s = [x for x in receipt["samples"] if x.get("view_target_is_cine")]
    def v3(o):
        return (o["x"], o["y"], o["z"]) if isinstance(o, dict) else tuple(o[:3])
    def fwd(p, y):
        p, y = math.radians(p), math.radians(y)
        return (math.cos(p)*math.cos(y), math.cos(p)*math.sin(y), math.sin(p))
    rows = []
    for x in sorted(s, key=lambda r: (r["n"], -r["t"])):
        cl, th, r = v3(x["cine_loc"]), v3(x["threat_loc"]), x["cine_rot"]
        d = (th[0]-cl[0], th[1]-cl[1], th[2]-cl[2])
        dist = math.sqrt(sum(c*c for c in d))
        f = fwd(r[0], r[1]); u = (d[0]/dist, d[1]/dist, d[2]/dist)
        c = max(-1.0, min(1.0, sum(a*b for a, b in zip(f, u))))
        rows.append({"n": x["n"], "t": round(x["t"], 2), "cam": [round(v, 1) for v in cl],
                     "yaw": round(r[1], 2), "pitch": round(r[0], 2),
                     "threat": [round(v, 1) for v in th],
                     "cone_deg": round(math.degrees(math.acos(c)), 2),
                     "dist_m": round(dist/100.0, 2),
                     "shot": "%s_CS_03_Dawn_cut_%03d.png" % (x.get("_map", "L_HomeDawn"), x["n"])})
    return rows

out = {"wave": "W7", "date": "2026-10-05/06", "built_at": time.strftime("%Y-%m-%dT%H:%M:%S")}

# ---------------- JOB 1 -----------------------------------------------------------------
pie = json.load(open(r"E:\GNight\_staging\w7_pie\result_L_HomeDawn.json", encoding="utf-8"))
rows = cone_rows(pie)
yaws = [r["yaw"] for r in rows]
worst = max(rows, key=lambda r: r["cone_deg"])
out["job1_cs03_dawn"] = {
    "verdict": "DONE -- the frozen yaw is gone and the shot is a tracking shot",
    "root_cause": ("author_cutscenes.py gave CS_03_Dawn a subject_path of THREE IDENTICAL points "
                   "(700,700,348.2), so _look_at returned the same (pitch,yaw) for all four keys "
                   "and the asset carried yaw +90.00 four times. The PIE receipt confirmed 90.00 on "
                   "all 32 sampled frames while he walked 733 cm to (42,1024.5). CS_01_Gate and "
                   "CS_02_Factory both got a path WITH the walk, which is why their yaw tracked."),
    "remedy": ("the IDENTICAL remedy, not a second idea: give the shot the antagonist's MEASURED "
               "walk and let _look_at derive the aim. Plus one extra key ON the walk's arc apex, "
               "because a straight yaw interpolated across frames 220..329 cuts the corner of an "
               "arc that runs (427.8,999.4) -> (244.8,1200.6) -> (42,1024.5)."),
    "certified_offline_authored_path": {"in_frame": "4965/4965", "worst_off_axis_deg": 9.95,
                                        "margin_to_half_fov_deg": 27.55, "half_fov_deg": 37.5,
                                        "distinct_positions": 15, "yaw_span_deg": 9.96},
    "realised_in_pie": {
        "map_assert_all_three_agree": pie["map_assert"]["all_three_agree"],
        "pie_world": pie["map_assert"]["pie_world"],
        "cine_frames": len(rows),
        "yaw_min": min(yaws), "yaw_max": max(yaws), "yaw_span": round(max(yaws)-min(yaws), 2),
        "yaw_was_before": 90.00,
        "worst_cone_deg": worst["cone_deg"], "worst_cone_at": {"n": worst["n"], "t": worst["t"]},
        "frames_with_cone_below_37_5": sum(1 for r in rows if r["cone_deg"] < 37.5),
        "per_frame": rows},
    "honest_limit": ("the certification is against the AUTHORED path and the AI did not walk it. "
                     "Tonight's route was a different one again (x 371..878, y 1006..1214), so the "
                     "REALISED worst is 29.50 deg, not the certified 9.95. Both numbers are "
                     "reported because quoting only the certified one would repeat the exact "
                     "over-statement this job was opened to fix."),
    "images_looked_at": [
        "w7_pie/L_HomeDawn_CS_03_Dawn_cut_000.png  -- SUBJECT PRESENT: a tall pale spindly "
        "endoskeleton shape, ~20% across frame, ~300 px of 720 tall, dawn-lit against flat bands",
        "w7_pie/L_HomeDawn_CS_03_Dawn_cut_017.png  -- subject present but riding the LEFT BORDER, "
        "a sliver at x 0..60 px, at a recorded cone of 19.19 deg",
        "w7_pie/L_HomeDawn_CS_03_Dawn_cut_031.png  -- EMPTY. Not bands: an exterior ROOF deck with "
        "a roof-monitor railing and the facade window below, i.e. the roof is genuinely between "
        "the lens and him at the worst cone of the cut"],
    "line_of_sight_established_by_render": (
        "w7_scout/ holds 9 editor renders. The three that matter are vantage (1300,120,415) aimed "
        "at the hold, the arc apex and the far end of the walk; I opened all three and all show "
        "OPEN FLOOR and furniture, not a wall filling frame. The old vantage (700,150,415) aimed at "
        "the apex also shows open floor, which is why the prior run's empty frames are NOT "
        "explained by occlusion at that position."),
    "asset_written": {"CS_01_Gate": "18937 B, sha DCB9585F8DD234C8",
                      "CS_02_Factory": "19080 B, sha ED939152DEF78C93",
                      "CS_03_Dawn": "19269 B, sha 5ECCDFF4200C9617 (was 19053 B / EAE660BCE2F747D3)",
                      "mtime_advanced": True},
}

# ---------------- JOB 2 -----------------------------------------------------------------
cb = json.load(open(r"E:\GNight\_staging\w7_cloth_bind.json", encoding="utf-8"))
sec = [s for s in cb["census_before"]["stages"] if s["stage"] == "section_table"]
out["job2_cloth_bind"] = {
    "verdict": "BLOCKED -- measured, not assumed. Nothing was written.",
    "blocker": ("USkeletalMesh has 3 sections in LOD 0 and ALL THREE carry geometry "
                "(463,536 / 14,824 / 4,868 triangles). "
                "UChaosClothAssetSKMClothingAsset::BindToSkeletalMesh binds the cloth asset TO AN "
                "EXISTING SECTION and does not add one, so every available section would hand its "
                "geometry to the cloth solver and the character would render as cloth."),
    "section_table": sec[0]["notes"] if sec else None,
    "cloth_asset_is_valid": {
        "num_simulation_models": 1, "sim_verts": 4586, "weight_maps": 3,
        "render_data_valid": 1, "sim_data_valid": 1,
        "note": "the garment is complete; only the host section is missing"},
    "the_binding_code_is_built": ("BindClothAssetToSection and CensusClothBinding are implemented "
                                  "in Source/GrandpaNight/GNClothCollectionAuthor.cpp and link; "
                                  "the python driver reaches them and the census returns real "
                                  "per-section numbers."),
    "three_engine_facts_that_refuted_the_brief": [
        "UChaosClothAsset does NOT derive from UClothingAssetBase -- UChaosClothAssetBase derives "
        "from USkinnedAsset (ClothAssetBase.h:45-49), so the obvious "
        "SetMeshClothingAssets({Cloth}) does not compile (C2440).",
        "What goes in the array is a WRAPPER, UChaosClothAssetSKMClothingAsset "
        "(ClothAssetSKMClothingAsset.h:18), whose outer MUST be the mesh "
        "(ensure at ClothAssetSKMClothingAsset.cpp:8).",
        "MeshLodIndex must EQUAL AssetLodIndex (ensure at ClothAssetSKMClothingAsset.cpp:13), "
        "which was not in the brief."],
    "next_step_required": ("add a 4th section to GN_Grandpa LOD 0 carrying the cloak geometry, "
                           "then bind section 3. That is mesh authoring, not binding, and it "
                           "changes the character, so it is not this job's call."),
    "bp_threat_unchanged": cb["bp_threat_unchanged"],
    "mesh_changed": cb["mesh_changed"],
}

# ---------------- JOB 3 -----------------------------------------------------------------
out["job3_build_and_suites"] = {
    "editor":   {"result": "Succeeded", "dll_bytes": 4188160, "dll_mtime": "2026-10-06 00:47:13",
                 "note": "advanced from 4152320 B / 2026-10-05 20:48:59, so the rebuild was real "
                         "and not a Copy-Item mtime skip"},
    "shipping": {"result": "Succeeded", "exe_bytes": 180814336, "exe_mtime": "2026-10-06 00:45:27"},
    "nullrhi": {"found": 219, "completed": 219, "missing": 0, "success": 218, "fail": 1,
                "engine_saw_filter": "GrandpaNight+NightWithGrandpa",
                "failing_test": "NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels",
                "baseline_match": "219/219/218/1 -- EXACT MATCH, no collateral flip"},
    "rhi":      {"found": 225, "completed": 225, "missing": 0, "success": 224, "fail": 1,
                 "engine_saw_filter": "GrandpaNight+NightWithGrandpa",
                 "render_tests_present": 7, "nullrhi_render_tests_present": 1,
                 "failing_test": "NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels",
                 "baseline_match": "225/225/224/1 -- EXACT MATCH, no collateral flip"},
    "the_one_failure_is_red_on_purpose": ("GNChaseTests.cpp:1924. NOT FIXED, per the brief."),
}
out["bp_threat_sha256_end_of_wave"] = "109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D"
out["bp_threat_bytes"] = 77735
out["bp_threat_verdict"] = "UNCHANGED -- identical at the start and the end of the wave"

with open(r"E:\GNight\_staging\W7_RECEIPT.md", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
print("wrote _staging/W7_RECEIPT.md")
print("job1 realised worst cone : %s deg at n=%s" % (worst["cone_deg"], worst["n"]))
print("job1 yaw span            : %.2f deg (was a frozen 90.00)" % (max(yaws)-min(yaws)))
print("job2 bound               : %s" % cb["bound"])