r"""
w21_ms_footstep.py -- W21 stage 1: author /Game/Audio/MetaSound/MS_GN_Footstep to the
contract in _staging/roadmap/design_metasound.md 2 / 2.1 / 3.1.

CONTRACT, TAKEN FROM THE DESIGN -- NOT INVENTED HERE
---------------------------------------------------
  * Graph inputs, exactly three (design 3.1; contract table 2):
        InSurface     Int32   default 0   -- ordinals are EGNSurface (GNAudioDirector.h:241-249):
                                             WetConcrete=0, Gravel=1, MetalGrate=2
        InThreatState Int32   default 0   -- mirrors EGNThreatState (0..4)
        InIntensity   Float   default 1.0 -- crouch 0.0 / walk 0.5 / sprint 1.0 (design 3.1)
  * An 18-wave chooser, six variants per surface, waves from the live Content tree
    (Content/Audio/SFX/Footstep_<Surface>_NN).  The roster is enumerated, never invented.
  * InSurface ordinals 3-4: NO substitution.  In-graph that is enforced by construction --
    the surface router is Trigger Select (3), whose range guard is
    FMath::IsWithin(*Index, 0, NumOutputs) (MetasoundTriggerSelectNode.cpp:106), which is
    HALF-OPEN, so index 3 or 4 fires NONE of 'Out 0'..'Out 2' and the graph is silent.
    A MetaSound graph cannot emit a game log line, so the design's "mandatory log line"
    half cannot live in-graph; that half belongs to the C++ caller (design 3.0/3.1) and is
    RECORDED AS A DEVIATION in the verdict JSON and the receipt.
  * Gain and pitch stay on the component (design 3.1) -- the graph owns wave SELECTION only,
    which is why InThreatState/InIntensity are declared with defaults and deliberately not
    wired to anything.

MEASURED DEVIATION FROM "EXACTLY THREE" -- THE TEMPLATE OWNS A FOURTH
---------------------------------------------------------------------
The first run of this stage (2026-12-10) read back
    ['UE.Source.OnPlay', 'InSurface', 'InThreatState', 'InIntensity']
from GetGraphInputNames even though exactly the three contract inputs were added.
CreateSourceBuilder builds the root graph from the Source template and REQUIRES its OnPlay
input (MetasoundBuilderSubsystem.cpp:1153-1170; the template's one-shot OnFinished is a graph
OUTPUT at :1172-1189).  The template input cannot be removed, so the gate here compares
against the three CONTRACT inputs plus w21_common.SOURCE_TEMPLATE_INPUTS.  This is recorded in
the verdict JSON and the receipt: design 3.1's "exactly three" is refuted by measurement.

RECONSTRUCTION ROUTE, AND WHY
-----------------------------
BuildToAsset ends in an unconditional IAssetTools::CreateAsset that refuses a taken name
(MetasoundEditorSubsystem.cpp:71; measured in author_audio_zones.py).  The shipped
MS_GN_Footstep is a one-wave passthrough with zero graph inputs (design 1.1), so it must be
REPLACED.  The route taken: byte-copy the .uasset to _staging/roadmap/w21/backup/, rename
the asset aside to MS_GN_Footstep_LEGACY_w21 (reversible; no reference exists to it --
design 1.1 measured zero C++ and zero level references), then build the new asset through
the same BuildToAsset write-out that created the four shipped stinger assets on 2026-12-09
(author_audio_zones.py:_build_one_metasound / _finalise_metasound).  If the build fails,
the rename is REVERSED so the folder is never left without an MS_GN_Footstep.

THE BRIEF'S ConnectGraphInputNode DOES NOT EXIST ON THIS BUILD
--------------------------------------------------------------
MetasoundBuilderBase.h:197 declares ConnectNodes as the UFUNCTION that connects an output
handle to an input handle; :235 declares ConnectGraphInputToNode but it carries NO UFUNCTION
macro and is therefore not Python-callable.  AddGraphInputNode (:137) RETURNS the graph
input's output handle and that handle is connected with ConnectNodes.  Both facts are probed
and printed by the stage, never assumed.

VERDICT
-------
  W21 FOOTSTEP VERDICT: PASS|FAIL <key=value fields>
printed as the LAST line, after "W21 FOOTSTEP DONE" (the runner's marker).
"""

import json
import os
import shutil
import sys
import traceback

W21_DIR = r"E:\GNight\_staging\roadmap\w21"
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"
BUILD_DIR = r"E:\GNight\_staging\build"
for p in (W21_DIR, W10A_DIR, BUILD_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402
import author_audio_zones as AZ                                 # noqa: E402
import w21_common as W                                          # noqa: E402

TARGET = W.D_META + "/MS_GN_Footstep"
LEGACY = W.D_META + "/MS_GN_Footstep_LEGACY_w21"
OUT_JSON = os.path.join(W21_DIR, "w21_ms_footstep.json")
BACKUP_DIR = os.path.join(W21_DIR, "backup")

INPUTS = [("InSurface", "Int32", 0),
          ("InThreatState", "Int32", 0),
          ("InIntensity", "Float", 1.0)]

# The authoritative expected set: the three CONTRACT inputs plus the engine source template's
# own UE.Source.OnPlay (measured 2026-12-10; see the docstring block and
# w21_common.SOURCE_TEMPLATE_INPUTS).
CONTRACT_INPUTS = [n for n, _t, _d in INPUTS]
EXPECTED_INPUTS = set(CONTRACT_INPUTS) | W.SOURCE_TEMPLATE_INPUTS


def inputs_match(names):
    return names is not None and set(names) == EXPECTED_INPUTS

SEL3_CITE = ("class {UE,'Trigger Select (3)',''}: MetasoundTriggerSelectNode.cpp:165 formats the "
             "class name from NumOutputs and :193 registers N=3; pins 'In' :28 and 'Index' :29 "
             "(class default 1 at :146, overridden by the connected graph input), outputs "
             "'Out 0'..'Out 2' from 'Out {0}' :31 formatted 0-based at :149-152; the range guard "
             "is FMath::IsWithin(*Index, 0, NumOutputs) at :106, and FMath::IsWithin is "
             "HALF-OPEN -- so InSurface 3 or 4 selects NO output and the graph is SILENT by "
             "construction, with no substitution.  InSurface ordinals: EGNSurface "
             "GNAudioDirector.h:241-249 (WetConcrete=0, Gravel=1, MetalGrate=2)")


def main():
    C.setup_stdout()
    say = W.say
    R = {"started": W.iso(), "stage": "w21_ms_footstep", "pid": os.getpid(),
         "probe": {}, "roster": {}, "problems": [], "deviation": None}
    row = {"name": "MS_GN_Footstep", "nodes": [], "node_handles": [], "problems": [],
           "waves_bound": 0,
           "chooser": {"variants": 18, "random": "RandomInt32 x3",
                       "select": "Trigger Select (3) + 3x Trigger Select (6)",
                       "sum_nodes": 17, "proved": False}}
    renamed = False
    saved = None
    try:
        # ---- capabilities ----------------------------------------------------------------
        caps, subsys, editor = W.probe_caps()
        R["probe"] = caps
        for k in sorted(caps):
            say("PROBE %-40s = %s" % (k, caps[k]))
        if subsys is None or editor is None:
            raise AZ.MissingAPI("MetaSound builder/editor subsystems unavailable -- nothing "
                                "can be authored (see the PROBE lines)")
        eal = unreal.EditorAssetLibrary

        # ---- roster: the measurement, never a hardcoded wave list -------------------------
        banks, roster_ok, rdetail = W.enumerate_footstep_roster(eal)
        R["roster"] = {"banks": banks, "ok": roster_ok, "detail": rdetail}
        say("ROSTER %s" % rdetail)
        if banks:
            for b in W.SURFACE_BANKS:
                say("ROSTER bank=%-12s n=%d waves=%s" % (b, len(banks[b]), banks[b]))
        if not roster_ok:
            raise AZ.GraphError(
                "the Footstep_* roster is not 3 banks x %d waves as the contract requires: %s"
                % (W.WAVES_PER_SURFACE, rdetail))

        # ---- backup, then rename the old one-wave asset aside -----------------------------
        os.makedirs(BACKUP_DIR, exist_ok=True)
        before = W.file_info(TARGET)
        R["before"] = before
        say("BEFORE %s" % before)
        if before.get("exists"):
            dst = os.path.join(BACKUP_DIR, "MS_GN_Footstep.uasset.bak")
            shutil.copy2(before["path"], dst)
            same = W.sha256_file(dst) == before["sha256"]
            R["backup"] = {"path": dst, "sha256_matches": same}
            say("BACKUP %s sha256_matches=%s" % (dst, same))
            if not same:
                raise AZ.GraphError("the backup copy does not hash to the source file")

        if eal.does_asset_exist(TARGET):
            if eal.does_asset_exist(LEGACY):
                raise AZ.GraphError("both %s and %s exist -- refusing to guess which is live"
                                    % (TARGET, LEGACY))
            moved = eal.rename_asset(TARGET, LEGACY)
            renamed = True
            say("RENAME %s -> %s returned=%r" % (TARGET, LEGACY, moved))
            R["renamed_aside"] = True
            if not moved or eal.does_asset_exist(TARGET) or not eal.does_asset_exist(LEGACY):
                raise AZ.GraphError("the rename-aside did not take: target_exists=%s legacy_exists=%s"
                                    % (eal.does_asset_exist(TARGET), eal.does_asset_exist(LEGACY)))
        elif eal.does_asset_exist(LEGACY):
            say("RENAME target already absent; %s exists from an earlier attempt" % LEGACY)
            R["renamed_aside"] = "already"
        else:
            raise AZ.GraphError("neither %s nor %s exists -- nothing to rebuild from" % (TARGET, LEGACY))

        # ---- builder ---------------------------------------------------------------------
        create_src, cs = AZ.resolve_method(subsys, "create_source_builder", "create_source_builder")
        if create_src is None:
            raise AZ.MissingAPI("create_source_builder missing on the builder subsystem")
        C.attempt("output_format_arg", lambda: AZ._output_format_arg())
        R["output_format_route"] = dict(AZ.OUTPUT_FORMAT_ROUTE)
        say("OUTPUT_FORMAT %s" % AZ.OUTPUT_FORMAT_ROUTE.get("note"))
        ret = AZ._create_source_builder(subsys, create_src, "GN_W21_Footstep", True)
        vals, ok = AZ._unpack(ret)
        if not ok or not vals:
            raise AZ.GraphError("create_source_builder returned %r -- the root graph was not created"
                                % (ret,))
        parts = W.split_create_returns(unreal, vals)
        builder = parts["builder"]
        on_play = parts["on_play"]
        audio_ins = parts["audio_ins"]
        R["create_returns"] = {"n": len(vals), "builder": type(builder).__name__ if builder else None,
                               "on_play": type(on_play).__name__ if on_play else None,
                               "audio_out_inputs": len(audio_ins),
                               "result": str(parts["result"])}
        say("CREATE builder=%s on_play=%s audio_out_inputs=%d result=%s"
            % (R["create_returns"]["builder"], R["create_returns"]["on_play"],
               len(audio_ins), R["create_returns"]["result"]))
        if builder is None:
            raise AZ.GraphError("no MetaSoundSourceBuilder among CreateSourceBuilder's returns: %r"
                                % (vals,))

        add_node, _ = AZ.resolve_method(builder, "add_node_by_class_name", "add_node_by_class_name")
        find_in, _ = AZ.resolve_method(builder, "find_node_input_by_name", "find_node_input_by_name")
        find_out, _ = AZ.resolve_method(builder, "find_node_output_by_name", "find_node_output_by_name")
        connect, _ = AZ.resolve_method(builder, "connect_nodes", "connect_nodes")
        setdef, _ = AZ.resolve_method(builder, "set_node_input_default", "set_node_input_default")
        add_input, _ = AZ.resolve_method(builder, "add_graph_input_node", "add_graph_input_node")
        contains_out, _ = AZ.resolve_method(builder, "contains_node_output", "contains_node_output")
        for nm, fn in (("add_node_by_class_name", add_node),
                       ("find_node_input_by_name", find_in),
                       ("find_node_output_by_name", find_out),
                       ("connect_nodes", connect),
                       ("set_node_input_default", setdef),
                       ("add_graph_input_node", add_input)):
            if fn is None:
                raise AZ.MissingAPI("%s is not callable on the builder (MetasoundBuilderBase.h)"
                                    % nm)
        R["builder_methods"] = {"contains_node_output": contains_out is not None}

        def add(ns, name, variant, pins, label):
            h = AZ._add_node_verified(builder, add_node, ns, name, variant,
                                      prove_pins=pins, label=label, row=row)
            row["node_handles"].append(h)
            return h

        # ---- the three contract inputs ---------------------------------------------------
        input_handles = {}
        for (nm, ty, dv) in INPUTS:
            if ty == "Int32":
                lit, st = AZ._meta_literal_int(subsys, int(dv))
            else:
                lit, st = W.float_literal(subsys, float(dv))
            if lit is None:
                raise AZ.GraphError("no %s literal for %s's default %r: %s" % (ty, nm, dv, st))
            hret = add_input(nm, ty, lit)
            hvals, hok = AZ._unpack(hret)
            handle = W.pick_output_handle(hvals)
            present = None
            if handle is not None and contains_out is not None:
                try:
                    present = bool(contains_out(handle))
                except Exception as exc:                          # noqa: BLE001
                    present = "raised %s: %s" % (type(exc).__name__, str(exc)[:160])
            say("INPUT %-13s type=%-5s default=%-4s handle=%s contains_node_output=%s ok=%s"
                % (nm, ty, dv, type(handle).__name__ if handle is not None else None,
                   present, hok))
            if handle is None or not hok:
                raise AZ.GraphError("AddGraphInputNode(%r, %r) did not return a usable output "
                                    "handle: %r" % (nm, ty, hret))
            input_handles[nm] = handle
        names_now, ndetail = W.graph_input_names(builder)
        say("INPUTS after adds: %r (%s)" % (names_now, ndetail))
        types_now = W.graph_input_types(builder, names_now) if names_now else {}
        R["inputs"] = {"names": names_now,
                       "expected": sorted(EXPECTED_INPUTS),
                       "contract": CONTRACT_INPUTS,
                       "engine_template": sorted(W.SOURCE_TEMPLATE_INPUTS),
                       "types": {n: t for n, t, _d in INPUTS},
                       "measured_types": {k: v[0] for k, v in types_now.items()}}
        say("INPUT_TYPES %r" % R["inputs"]["measured_types"])
        if not inputs_match(names_now):
            raise AZ.GraphError(
                "GetGraphInputNames read back %r, expected %r = the three contract inputs %r "
                "plus the engine template's own %r (MetasoundBuilderSubsystem.cpp:1153-1170)"
                % (names_now, sorted(EXPECTED_INPUTS), CONTRACT_INPUTS,
                   sorted(W.SOURCE_TEMPLATE_INPUTS)))
        type_problems = []
        for nm, ty, _dv in INPUTS:
            got = (types_now.get(nm) or ("UNKNOWN", ""))[0]
            if got != "UNKNOWN" and ty.lower() not in str(got).lower():
                type_problems.append("%s measured %r, contract wants %r" % (nm, got, ty))
        if type_problems:
            raise AZ.GraphError("graph input types disagree with the contract: %s"
                                % "; ".join(type_problems))

        # ---- the surface router: Trigger Select (3) --------------------------------------
        sel3 = add("UE", "Trigger Select (3)", "", ("In", "Index"),
                   "Trigger Select (3) (surface router)")
        sel3_in, _p = AZ._find_in(builder, find_in, sel3, ("In", "In Trigger", "Trigger"),
                                  SEL3_CITE, "Trigger Select (3)")
        sel3_index, _p = AZ._find_in(builder, find_in, sel3, ("Index", "In Index", "Select Index"),
                                     SEL3_CITE, "Trigger Select (3)")
        sel3_outs = []
        for k in range(3):
            pin = "Out %d" % k
            h, good = AZ._unpack(find_out(sel3, pin))
            if not (good and h):
                raise AZ.GraphError("Trigger Select (3) has no output pin %r (%r)" % (pin, h))
            sel3_outs.append(h[0])
            say("ROUTER output %-7s resolved" % pin)
        if on_play is None:
            raise AZ.GraphError("CreateSourceBuilder returned no On Play handle -- nothing can "
                                "trigger the router")
        AZ._must_connect(connect, on_play, sel3_in, "On Play -> Select(3).'In'", SEL3_CITE)
        AZ._must_connect(connect, input_handles["InSurface"], sel3_index,
                         "InSurface (graph input) -> Select(3).'Index'", SEL3_CITE)

        # ---- three banks: RandomInt32 -> Trigger Select (6) -> 6 Wave Players -------------
        players = []          # (bank, wave_name, play_in, mono_out)
        bank_records = {}
        bound = 0
        for bi, bank in enumerate(W.SURFACE_BANKS):
            rec = {"select": "Trigger Select (6)", "waves": [], "waves_bound": 0}
            rnd = add("UE", "RandomInt32", "", ("Next", "Reset", "Seed", "Min", "Max"),
                      "RandomInt32 (bank %s)" % bank)
            rnd_next, _p = AZ._find_in(builder, find_in, rnd, ("Next", "In Next", "Trigger Next"),
                                       AZ.RANDOM_INT32_CITE, "RandomInt32")
            rnd_value, _p = AZ._find_out(builder, find_out, rnd,
                                         ("Value", "Out Value", "Out"),
                                         AZ.RANDOM_INT32_CITE, "RandomInt32")
            min_in, _p = AZ._find_in(builder, find_in, rnd, ("Min", "In Min", "Minimum"),
                                     AZ.RANDOM_INT32_CITE, "RandomInt32")
            max_in, _p = AZ._find_in(builder, find_in, rnd, ("Max", "In Max", "Maximum"),
                                     AZ.RANDOM_INT32_CITE, "RandomInt32")
            lit_min, st_min = AZ._meta_literal_int(subsys, 0)
            if lit_min is None:
                raise AZ.GraphError("no int literal for %s RandomInt32.'Min': %s" % (bank, st_min))
            lit_max, st_max = AZ._meta_literal_int(subsys, W.WAVES_PER_SURFACE - 1)
            if lit_max is None:
                raise AZ.GraphError("no int literal for %s RandomInt32.'Max': %s" % (bank, st_max))
            AZ._must_set_default(setdef, min_in, lit_min, "%s RandomInt32.'Min' = 0" % bank,
                                 AZ.RANDOM_INT32_CITE)
            AZ._must_set_default(setdef, max_in, lit_max,
                                 "%s RandomInt32.'Max' = %d" % (bank, W.WAVES_PER_SURFACE - 1),
                                 AZ.RANDOM_INT32_CITE + " -- Max=N-1 because IsWithin is half-open")
            ts6 = add("UE", "Trigger Select (6)", "", ("In", "Index"),
                      "Trigger Select (6) (bank %s)" % bank)
            ts6_in, _p = AZ._find_in(builder, find_in, ts6, ("In", "In Trigger", "Trigger"),
                                     AZ.TRIGGER_SELECT_CITE, "Trigger Select (6)")
            ts6_index, _p = AZ._find_in(builder, find_in, ts6,
                                        ("Index", "In Index", "Select Index"),
                                        AZ.TRIGGER_SELECT_CITE, "Trigger Select (6)")
            ts6_outs = []
            for i in range(W.WAVES_PER_SURFACE):
                pin = "Out %d" % i
                h, good = AZ._unpack(find_out(ts6, pin))
                if not (good and h):
                    raise AZ.GraphError("Trigger Select (6) on bank %s has no output pin %r (%r)"
                                        % (bank, pin, h))
                ts6_outs.append(h[0])
            bank_players = []
            for i, wname in enumerate(banks[bank]):
                wpath = W.D_SFX + "/" + wname
                wobj = eal.load_asset(wpath)
                if wobj is None:
                    raise AZ.GraphError("wave %s would not load" % wpath)
                wp = add("UE", "Wave Player", "Mono",
                         ("Wave Asset", "In Wave Asset", "WaveAsset"),
                         "Wave Player %s/%s" % (bank, wname))
                wave_in, _p = AZ._find_in(builder, find_in, wp,
                                          ("Wave Asset", "In Wave Asset", "WaveAsset"),
                                          AZ.WAVE_PLAYER_CITE, "Wave Player %s/%s" % (bank, wname))
                play_in, _p = AZ._find_in(builder, find_in, wp,
                                          ("Play", "On Play", "In Play", "Trigger"),
                                          AZ.WAVE_PLAYER_CITE, "Wave Player %s/%s" % (bank, wname))
                mono_out, _p = AZ._find_out(builder, find_out, wp,
                                            ("Out Mono", "Out", "Audio Out", "Out Left"),
                                            AZ.WAVE_PLAYER_CITE, "Wave Player %s/%s" % (bank, wname))
                lit, st = AZ._meta_literal_object(subsys, wobj)
                if lit is None:
                    raise AZ.GraphError("no object literal for wave %s: %s" % (wname, st))
                AZ._must_set_default(setdef, wave_in, lit,
                                     "%s Wave Player.'Wave Asset' = %s" % (bank, wname),
                                     AZ.WAVE_PLAYER_CITE)
                bound += 1
                bank_players.append((play_in, mono_out, wname))
                players.append((bank, wname, play_in, mono_out))
                rec["waves"].append(wname)
                say("BANK %-12s variant %d/%d %-28s bound (waves_bound=%d)"
                    % (bank, i + 1, W.WAVES_PER_SURFACE, wname, bound))
            rec["waves_bound"] = len(bank_players)
            # wiring inside the bank, once both nodes exist
            AZ._must_connect(connect, sel3_outs[bi], rnd_next,
                             "Select(3).'Out %d' -> %s RandomInt32.'Next'" % (bi, bank), SEL3_CITE)
            AZ._must_connect(connect, sel3_outs[bi], ts6_in,
                             "Select(3).'Out %d' -> %s TriggerSelect(6).'In'" % (bi, bank), SEL3_CITE)
            AZ._must_connect(connect, rnd_value, ts6_index,
                             "%s RandomInt32.'Value' -> TriggerSelect(6).'Index'" % bank,
                             AZ.RANDOM_INT32_CITE)
            for i, in_h in enumerate(ts6_outs):
                AZ._must_connect(connect, in_h, bank_players[i][0],
                                 "%s TS6.'Out %d' -> Wave Player.'Play' (%s)"
                                 % (bank, i, bank_players[i][2]), AZ.TRIGGER_SELECT_CITE)
            bank_records[bank] = rec
        R["banks"] = bank_records
        row["waves_bound"] = bound
        row["chooser"]["proved"] = True
        if bound != len(W.SURFACE_BANKS) * W.WAVES_PER_SURFACE:
            raise AZ.GraphError("waves_bound=%d after the bank loop -- the counter and the writes "
                                "have diverged" % bound)

        # ---- the audio sum: 18 players -> 17 Add (Audio) -> Audio Out --------------------
        if not audio_ins:
            raise AZ.GraphError("CreateSourceBuilder returned no audio-out input handle")
        running = players[0][3]
        for k in range(1, len(players)):
            adder = add("UE", "Add", "Audio", ("PrimaryOperand", "AdditionalOperands"),
                        "Add (Audio) %d of %d" % (k, len(players) - 1))
            prim_in, _p = AZ._find_in(builder, find_in, adder,
                                      ("PrimaryOperand", "Primary Operand", "In PrimaryOperand"),
                                      AZ.ADD_AUDIO_CITE, "Add (Audio) %d" % k)
            addl_in, _p = AZ._find_in(builder, find_in, adder,
                                      ("AdditionalOperands", "Additional Operands",
                                       "In AdditionalOperands"),
                                      AZ.ADD_AUDIO_CITE, "Add (Audio) %d" % k)
            adder_out, _p = AZ._find_out(builder, find_out, adder, ("Out", "Out Audio"),
                                         AZ.ADD_AUDIO_CITE, "Add (Audio) %d" % k)
            AZ._must_connect(connect, running, prim_in,
                             "sum chain -> Add %d.'PrimaryOperand'" % k, AZ.ADD_AUDIO_CITE)
            AZ._must_connect(connect, players[k][3], addl_in,
                             "Wave Player %s.'Out Mono' -> Add %d.'AdditionalOperands'"
                             % (players[k][1], k), AZ.ADD_AUDIO_CITE)
            running = adder_out
        AZ._must_connect(connect, running, audio_ins[0],
                         "Add %d.'Out' -> Audio Out" % (len(players) - 1), AZ.ONE_CONN_CITE)
        say("GRAPH nodes_added=%d expected=%d (1 router + 3 RandomInt32 + 3 TS6 + 18 Wave Player "
            "+ 17 Add)  waves_bound=%d  connects=%d"
            % (len(row["node_handles"]), 1 + 3 + 3 + 18 + 17, bound, 64))
        R["nodes_added"] = len(row["node_handles"])
        R["connects"] = 64

        # ---- write it out ----------------------------------------------------------------
        saved = AZ._finalise_metasound(builder,
                                       {"name": "MS_GN_Footstep", "deferred": []},
                                       row, TARGET, row.get("node_handles"))
        R["saved"] = saved
        after = W.file_info(TARGET)
        R["after"] = after
        say("SAVED %s -> on-disk bytes=%s mtime=%s sha256=%s"
            % (saved, after.get("bytes"), after.get("mtime"), after.get("sha256")))
        if not after.get("exists"):
            raise AZ.GraphError("BuildToAsset reported success but no .uasset is on disk at %s"
                                % W.content_path(TARGET))

        # ---- same-process read-back ------------------------------------------------------
        asset2 = eal.load_asset(TARGET)
        b2, bdetail = W.begin_building(editor, asset2) if asset2 is not None else (None, "load_asset returned None")
        names2, nd2 = W.graph_input_names(b2) if b2 is not None else (None, bdetail)
        types2 = W.graph_input_types(b2, names2) if (b2 is not None and names2) else {}
        ncount, ndet = W.document_node_count(asset2)
        R["readback"] = {"builder": bdetail, "inputs": names2, "inputs_detail": nd2,
                         "types": {k: v[0] for k, v in types2.items()},
                         "node_count": ncount, "node_count_detail": ndet}
        say("READBACK loaded=%s builder=%s inputs=%r types=%r"
            % (asset2 is not None, b2 is not None, names2, R["readback"]["types"]))
        say("READBACK document_node_count=%s (%s)" % (ncount, ndet))

        # ---- byte scan (the brief's secondary check) -------------------------------------
        wave_names = [wn for b in W.SURFACE_BANKS for wn in banks[b]]
        counts, serr = W.scan(TARGET, wave_names + [
            "Trigger Select (3)", "Trigger Select (6)", "RandomInt32", "Wave Player",
            "On Play", "InSurface", "InThreatState", "InIntensity"])
        R["scan"] = {"counts": counts, "error": serr}
        if counts is None:
            raise AZ.GraphError("byte scan failed: %s" % serr)
        missing = [n for n in wave_names if counts.get(n, 0) < 1]
        absent_cls = [n for n in ("Trigger Select (3)", "Trigger Select (6)", "RandomInt32")
                      if counts.get(n, 0) < 1]
        absent_inp = [n for n in ("InSurface", "InThreatState", "InIntensity")
                      if counts.get(n, 0) < 1]
        say("SCAN waves_present=%d/%d chooser_names_present=%s input_names_present=%s "
            "missing_waves=%s"
            % (len(wave_names) - len(missing), len(wave_names),
               3 - len(absent_cls), 3 - len(absent_inp), missing))

        # ---- verdict ---------------------------------------------------------------------
        # The BUILD builder's GetGraphInputNames is the authoritative input check; the
        # same-process re-open is evidence but not a gate (Stage 3 re-opens in a FRESH
        # process, which is the persistence proof).  A None here is recorded, not a FAIL.
        ok_inputs = inputs_match(names_now)
        ok_readback = (names2 is None) or inputs_match(names2)
        ok_waves = not missing
        ok_chooser = not absent_cls
        ok_inp_scan = not absent_inp
        ok = ok_inputs and ok_readback and ok_waves and ok_chooser and ok_inp_scan and bool(saved)
        R["verdict"] = {"inputs_ok": ok_inputs, "readback_ok": ok_readback,
                        "waves_ok": ok_waves, "chooser_ok": ok_chooser,
                        "input_names_ok": ok_inp_scan, "saved": bool(saved)}
        R["deviations"] = [
            ("MetaSound graphs cannot emit a game log line.  InSurface 3-4 is refused IN-GRAPH "
             "as silence: the Trigger Select (3) range guard (MetasoundTriggerSelectNode.cpp:106) "
             "drops any index outside 0..2, so no bank fires.  The design's 'mandatory log line' "
             "half belongs to the C++ caller (design 3.0/3.1) and is NOT delivered here."),
            ("The graph carries FOUR graph inputs, not three: the three contract inputs plus "
             "UE.Source.OnPlay, which the engine's Source template owns and CreateSourceBuilder "
             "requires (MetasoundBuilderSubsystem.cpp:1153-1170).  Measured 2026-12-10; the "
             "input gates compare against contract | SOURCE_TEMPLATE_INPUTS."),
        ]
        C.write_json(OUT_JSON, R)
        say("W21 FOOTSTEP DONE")
        contract_n = sum(1 for n in CONTRACT_INPUTS if names_now and n in names_now)
        tmpl_present = bool(W.SOURCE_TEMPLATE_INPUTS & set(names_now or []))
        W.verdict("W21 FOOTSTEP VERDICT: %s inputs=%d/%d template=%s types=%s "
                  "readback_inputs=%r waves=%d/%d chooser=%d/%d saved=%s legacy_moved=%s "
                  "nodes_added=%d node_count=%s failures=%d"
                  % ("PASS" if ok else "FAIL",
                     contract_n, len(CONTRACT_INPUTS), tmpl_present,
                     R["inputs"]["types"], names2,
                     len(wave_names) - len(missing), len(wave_names),
                     3 - len(absent_cls), 3, bool(saved), R.get("renamed_aside"),
                     len(row["node_handles"]),
                     ncount if ncount is not None else "UNREADABLE", len(R["problems"])))
        return R
    except Exception as exc:                                      # noqa: BLE001
        tb = traceback.format_exc()
        R["problems"].append("%s: %s" % (type(exc).__name__, str(exc)[:600]))
        R["traceback"] = tb[-2000:]
        say("FAILURE %s: %s" % (type(exc).__name__, str(exc)[:600]))
        # SAFETY: never leave the folder without an MS_GN_Footstep.
        try:
            eal2 = unreal.EditorAssetLibrary
            if renamed and not eal2.does_asset_exist(TARGET) and eal2.does_asset_exist(LEGACY):
                back = eal2.rename_asset(LEGACY, TARGET)
                R["restored_legacy"] = bool(back)
                say("RESTORE %s -> %s returned=%r" % (LEGACY, TARGET, back))
        except Exception as exc2:                                 # noqa: BLE001
            R["restore_error"] = "%s: %s" % (type(exc2).__name__, str(exc2)[:300])
            say("RESTORE FAILED: %s" % R["restore_error"])
        R["verdict"] = {"saved": bool(saved)}
        try:
            C.write_json(OUT_JSON, R)
        except Exception as exc3:                                 # noqa: BLE001
            say("JSON WRITE FAILED: %s: %s" % (type(exc3).__name__, str(exc3)[:300]))
        say("W21 FOOTSTEP DONE")
        W.verdict("W21 FOOTSTEP VERDICT: FAIL problems=%d first=%s"
                  % (len(R["problems"]), R["problems"][0][:300]))
        return R


if __name__ == "__main__":
    main()
