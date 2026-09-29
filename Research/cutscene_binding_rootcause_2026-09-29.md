# The three cutscenes have no object bindings, and the authoring script was reporting green

Measured 2026-09-29. **Not fixed.** Recorded because the false-green is now gone
and the actual root cause is one level deeper than the first diagnosis.

## What the editor says about the saved assets

Queried through the MCP bridge, `SequencerTools.get_bindings`, per sequence:

```
CS_01_Gate:    ref /Game/GrandpaNight/Cutscenes/CS_01_Gate.CS_01_Gate      binding_count 0
CS_02_Factory: ref /Game/GrandpaNight/Cutscenes/CS_02_Factory.CS_02_Factory binding_count 0
CS_03_Dawn:    ref /Game/GrandpaNight/Cutscenes/CS_03_Dawn.CS_03_Dawn      binding_count 0
```

Zero, all three. Their event tracks exist and were verified separately, so the
sequences are not empty — they are sequences whose camera binding was never
created.

## The first diagnosis, which was itself incomplete

The obvious reading was a type error at the camera cut. That part is real and
measured:

```
TypeError: MovieSceneCameraCutSection: Failed to convert type 'Guid' to property
'CameraBindingID' (StructProperty) for attribute 'camera_binding_id'
NativizeStructInstance: Cannot nativize 'Guid' as 'MovieSceneObjectBindingID'
```

`camera_binding_id` is an `FMovieSceneObjectBindingID` — a **struct** — and the
script passed a bare `Guid`. The old comment in the script went further and
claimed the struct "has no python-reachable constructor from a Guid", using that
as the reason to pass the bare Guid anyway. That reasoning was self-defeating: the
write raised, the raise was caught, the cut was left unbound, and the run still
printed `0 failures`.

Attempts to construct the struct, all measured on this build:

| Attempt | Result |
|---|---|
| `MovieSceneObjectBindingID(guid)` | `TypeError: call() takes at most 0 arguments (1 given)` |
| `.static_struct()` then call it | `TypeError: 'ScriptStruct' object is not callable` |
| `MovieSceneObjectBindingID()` then `set_editor_property("guid", g)` | the write **silently does not take** — reads back `00000000000000000000000000000000` |
| `set_camera_binding_id(struct)` with a default struct | accepted without raising, i.e. bound to nothing |

## The actual root cause, one level deeper

The last row of that failure log is the tell:

```
FAIL  CS_01_Gate: the CameraBindingID struct came back ALL-ZERO
      (set 00000000000000000000000000000000, read back 00000000000000000000000000000000)
```

The guid is not being lost on the way into the struct. **The guid was already
zero when it left `binding.get_id()`** — because the binding does not exist.
`LevelSequenceEditorSubsystem.add_spawnable_from_class` prints

```
binding added via LevelSequenceEditorSubsystem.add_spawnable_from_class
```

and returns a handle, but `get_bindings` on the saved asset reports **zero**. So
the binding is never created; the script's success message is reporting the
*return* of a call whose effect did not survive.

The three `.uasset` files are also **byte-identical before and after a
successful-looking run** (12951 / 13091 / 13067 B, unchanged across four
consecutive runs), which is the same fact from the other side: nothing is being
persisted.

An earlier session used the deprecated `seq.add_spawnable_from_class` route and
logged "It worked, so nothing was lost." It did not work. That sentence is the
origin of the false green.

## What changed anyway, and it matters

An unbound camera cut is now a **FAILURE**, not a warning:

- previously: `3 warnings, 0 failures` → `REAL RUN COMPLETE` → saved three broken
  cutscenes;
- now: `0 warnings, 3 failures` → `STAGE 5 SAVE SKIPPED -- 3 failure(s) above, so
  nothing was saved and no partial cutscene is left on disk` → assets unchanged.

The save-skip guard already existed and did its job. What was missing was the
severity: a warning is advice, a green run is a claim, and this run was making a
false claim. Three cutscenes whose camera never cuts are broken content, not
advice.

The read-back is also now checked for a **non-zero** guid, not merely for being a
struct — because a default-constructed struct nativises fine, the setter accepts
it silently, and the read-back looks structurally correct. That intermediate
version of the fix reported `0 warnings, 0 failures` and saved three null-bound
cutscenes before the zero-guid test caught it. An identity check on a wrapper
object is not a value check.

## What is still needed

A binding that actually persists. Two things are unproven and both matter:

1. **Why `add_spawnable_from_class` does not persist.** It returns a handle and
   prints success. Candidates not yet distinguished: the object is not marked
   dirty before save, the sequence is saved before the binding is committed, or
   the binding is created on a transient sequence. The byte-identical .uasset
   across four runs is the strongest clue and it has not been explained.
2. **Whether the event tracks survive the same save**, since they are on the
   master track and were previously reported as present. If the whole package is
   not being written, the event track finding may be stale too. That is the more
   worrying half and it is **UNVERIFIED** — the event tracks were confirmed on a
   different run, not on the assets as they stand now.

Until (1) is answered, the three Sequencer cutscenes are **event-only sequences
with no camera**, and the Director Blueprint endpoint that receives their events
is still unwritten. Outcome 5's cutscene half is not met.
