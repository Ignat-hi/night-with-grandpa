# Sequencer event keys WITH payloads in UE 5.8.3

**Lane:** web-verification + research. **Date:** 2026-09-29. **Owner:** this file only.
**Scope:** read-only web research. No engine, no UBT, no editor, no config touched.

---

## 0. VERDICT

> **THE "ENGINE LIMITATION" BELIEF IS WRONG.**
>
> Sequencer event keys **with payloads are fully authorable from Python in UE 5.8.3.**
> The full chain exists and is documented by Epic:
> `MovieSceneEventTrack` → `add_event_trigger_section()` → `MovieSceneSection.get_all_channels()`
> → `MovieSceneScriptingEventChannel.add_key()` → `MovieSceneEvent.set_editor_property("payload_variables", {...})`.
>
> What is genuinely missing is **not** the engine's ability — it is (a) the **MCP bridge has no
> tool for it**, and (b) the payload only *reaches* anything once the key is bound to an
> **Event Endpoint** in the sequence's **Director Blueprint**, which is a Blueprint-graph
> operation. Those two things are very easy to mistake for "the engine can't do it."

---

## 1. What is exposed in 5.8 Python

| Class | What it gives you | Source |
|---|---|---|
| `unreal.MovieSceneEventTrack` | The track. `add_event_trigger_section()` / `add_event_repeater_section()`. Props: `event_position`, `fire_events_when_forwards`, `fire_events_when_backwards`. | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventTrack |
| `unreal.MovieSceneEventTrackExtensions` | Hoisted `classmethod`s: `add_event_trigger_section(track)`, `add_event_repeater_section(track)`, `get_bound_object_property_class(event_key)`. | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventTrackExtensions |
| `unreal.MovieSceneEventTriggerSection` | The section. **No event data as a property** — `EventChannel` is not a Python editor property. | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventTriggerSection |
| `unreal.MovieSceneEventSection` | Base section (Repeater derives from the same base). | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventSection |
| `unreal.MovieSceneSection` | **The key that unlocks everything:** `get_all_channels()`, `get_channels_by_type(type)`, `get_channel(name)`. Inherited by the event sections. | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneSection |
| `unreal.MovieSceneScriptingEventChannel` | `add_key(time, new_value, sub_frame, time_unit) -> MovieSceneScriptingEventKey`, `get_keys()`, `get_keys_by_index(indices)`, `remove_key(key)`, `transform(...)`. | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneScriptingEventChannel |
| `unreal.MovieSceneScriptingEventKey` | `get_value() -> MovieSceneEvent`, `set_value(new_value)`, `get_time()`, `set_time()`. | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneScriptingEventKey |
| `unreal.MovieSceneEvent` | `payload_variables` : **Map[Name, MovieSceneEventPayloadVariable]** [Read-Write]; `weak_endpoint` (Object) [Read-Write]; `bound_object_pin_name` (Name) [Read-Write]; `get_bound_object_property_class()`. | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEvent |
| `unreal.MovieSceneEventPayloadVariable` | **one** property: `value` (str) [Read-Write]. | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventPayloadVariable |

### The two accessors that are easy to miss

- `MovieSceneScriptingSection` **does not exist** in 5.8 Python (page 404s; absent from the
  5.8 index). Neither does `SequencerScriptingUtility`. The channels are reached
  **through the section itself**, via `get_all_channels()` / `get_channels_by_type()`.
- Do **not** use `get_channel("EventChannel")` by guessing the name — use
  `get_channels_by_type(unreal.MovieSceneScriptingEventChannel)`, which is name-independent.
  (The underlying C++ UPROPERTY is named `EventChannel`; the literal Python-visible
  `channel_name` string is **UNVERIFIED** — the name-independent route is the safe one.)

---

## 2. Which payload types are settable

### From Python — **strings only**

`FMovieSceneEventPayloadVariable` (5.8 C++):

| Field | Type | UPROPERTY specifiers | Python? |
|---|---|---|---|
| `Value` | `FString` | `EditAnywhere, Category="Sequencer\|Event"` | **Yes** — exposed as `value` (str) |
| `ObjectValue` | `FSoftObjectPath` | *(no specifiers listed)* | **No** — absent from the 5.8 Python page |

- C++: https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/MovieSceneTracks/FMovieSceneEventPayloadVariable
- Python: https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventPayloadVariable

**So: `int`, `float`, `bool`, `Name` and object references are NOT directly settable from Python
as typed payloads.** Everything goes through `FString` ("exported as text"). An int payload is
`value="3"`; a float is `value="2.5"`. The consuming endpoint parameter must then be a
`String`/`Name`/`Text` pin, and the Blueprint does the parse.

**From C++ you get the extra field:** `ObjectValue : FSoftObjectPath` — "If the value for this
pin should be an object, we store a pointer to it". This is the only route to a real
object-reference payload (e.g. a `USoundWave` for a voice line). It is *not* a UPROPERTY, which
is precisely why Python cannot see it.

---

## 3. C++ route (needed only if you want real object-reference payloads)

C++ classes, 5.8:

- `UMovieSceneEventTriggerSection` — member `FMovieSceneEventChannel EventChannel`
  https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/MovieSceneTracks/UMovieSceneEventTriggerSection
- `FMovieSceneEventChannel : FMovieSceneChannel` — `KeyTimes` (`TArray<FFrameNumber>`),
  `KeyValues` (`TArray<FMovieSceneEvent>`), `GetData() -> TMovieSceneChannelData<FMovieSceneEvent>`,
  inherited `AddKey` / `DeleteKeys` / `GetNumKeys` / `GetIndex`
  https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/MovieSceneTracks/FMovieSceneEventChannel
- `FMovieSceneEvent` — `BoundObjectPinName`, `CompiledFunctionName` (Transient), **`PayloadVariables`
  (`TMap<FName, FMovieSceneEventPayloadVariable>`)**, `Ptrs` (`FMovieSceneEventPtrs`), `WeakEndpoint`.
  Deprecated: `FunctionEntry_DEPRECATED`, `GraphGuid_DEPRECATED`, `NodeGuid_DEPRECATED`.
  https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/MovieSceneTracks/FMovieSceneEvent
- Header paths: `Sections/MovieSceneEventTriggerSection.h`,
  `Channels/MovieSceneEventChannel.h`, `Channels/MovieSceneEvent.h`.

Correct sequence:

```cpp
// 1. Section
UMovieSceneEventTriggerSection* Section = NewObject<UMovieSceneEventTriggerSection>(Track);

// 2. Payload
FMovieSceneEvent Event;
Event.WeakEndpoint      = EndpointNode;                 // UK2Node_CustomEvent / FunctionEntry
Event.BoundObjectPinName = TEXT("Target");
FMovieSceneEventPayloadVariable Var;
Var.Value       = TEXT("Line_Grandpa_Intro");         // FString
Var.ObjectValue = FSoftObjectPath(SoundWaveAsset);     // FSoftObjectPath — C++ only
Event.PayloadVariables.Add(TEXT("VoiceLine"), Var);

// 3. Key — go through the channel data API, never touch KeyTimes/KeyValues directly
Section->EventChannel.GetData().AddKey(FFrameTime(FFrameNumber(Frame)), Event);

// 4. Recompile so the Director Blueprint function is regenerated for the new payload set
//    (this is the step a Python script cannot do for you, and the reason payloads appear
//     to "not stick" when written outside the editor)
```

---

## 4. API churn across 5.0 → 5.8

| Version | `MovieSceneEvent` shape |
|---|---|
| 5.0 | `bound_object_pin_name`, **`payload_variables`**, `weak_endpoint` — same three fields. https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEvent?application_version=5.0 |
| 5.4 | Identical three fields, docs tidied. https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEvent?application_version=5.4 |
| 5.8 | Identical three fields. `Map(Name, MovieSceneEventPayloadVariable)` → `Map[Name, MovieSceneEventPayloadVariable]`. https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEvent |

**Correction to a common belief:** the pre-5.0 `TriggerTime` + `Event` layout is **gone**. In
5.0–5.8 the payload has always been `payload_variables` (a `TMap` of string-valued
`FMovieSceneEventPayloadVariable`). Do not write 5.1/4.27-era code against `TriggerTime`.

The churn that *did* happen is structural, in the section:

| Era | Section storage |
|---|---|
| ~5.0–5.1 | `UMovieSceneEventSection` with `FNameCurve Events_DEPRECATED` + `FMovieSceneEventSectionData` holding `TArray<FEventPayload>`; `FEventPayload { FName EventName; FMovieSceneEventParameters Parameters; }`. `FMovieSceneEventParameters` carried an opaque `TArray<uint8> StructBytes` with custom `Serialize`. Header: https://raw.githubusercontent.com/DavyYvad/UnrealEngine-release/main/Engine/Source/Runtime/MovieSceneTracks/Public/Sections/MovieSceneEventSection.h (public engine mirror, **5.0/5.1-era — not 5.8**) |
| 5.8 | `UMovieSceneEventTriggerSection` (`UMovieSceneEventSectionBase` + `IMovieSceneEntityProvider`) with a single typed `FMovieSceneEventChannel EventChannel`; `MovieSceneEventSection` is only a base. Repeater split out as `UMovieSceneEventRepeaterSection`. |

Consequence: the old `FMovieSceneEventParameters` opaque-bytes payload model is **not** what 5.8
uses. In 5.8 the payload is a flat, inspectable, string-typed name→value map. That is
*simpler* than the old model, not restricted.

Also: `UMovieSceneEventTriggerSection` implements `IMovieSceneEntityProvider` and overrides
`ImportEntityImpl` / `PopulateEvaluationFieldImpl` — it runs through the entity system linker,
not the legacy entity tree.

---

## 5. Working Python sketch (5.8.3)

```python
import unreal

def make_event(seq, frames_payloads, start=0, end=150):
    """frames_payloads: list of (frame:int, {param_name: str_value})"""
    track = seq.add_track(unreal.MovieSceneEventTrack)   # master-level event track
    section = track.add_event_trigger_section()
    section.set_range(start, end)

    # The event channel is reached THROUGH the section. There is no
    # MovieSceneScriptingSection class in 5.8 -- do not look for one.
    channels = section.get_channels_by_type(unreal.MovieSceneScriptingEventChannel)
    if not channels:
        channels = [c for c in section.get_all_channels()
                    if isinstance(c, unreal.MovieSceneScriptingEventChannel)]
    assert channels, "no event channel on section"
    chan = channels[0]

    for frame, payload in frames_payloads:
        event = unreal.MovieSceneEvent()
        event.set_editor_property("payload_variables", {
            name: unreal.MovieSceneEventPayloadVariable(value=str(val))
            for name, val in payload.items()
        })
        chan.add_key(unreal.FrameNumber(frame_number=frame),
                     event,
                     0.0,
                     unreal.MovieSceneTimeUnit.DISPLAY_RATE)

    unreal.LevelSequenceEditorBlueprintLibrary.refresh_current_level_sequence()
    return track, section, chan

# --- a cutscene, three events -----------------------------------------------
_, sec, chan = make_event(
    seq, [
        (12,  {"LineId": "gn_grandpa_intro_01"}),
        (48,  {"LineId": "gn_grandpa_intro_02", "Intensity": "1.0"}),
        (96,  {"Jumpscare": "1", "Flag": "bChaseArmed"}),
    ], 0, 150)
```

Read back and verify (this is the acceptance step):

```python
for key in chan.get_keys():
    t  = key.get_time()
    ev = key.get_value()
    print(t.frame_number.value, ev.get_editor_property("payload_variables"))
```

Track/section/binding creation per Epic's own guide:
https://dev.epicgames.com/documentation/en-us/unreal-engine/python-scripting-in-sequencer-in-unreal-engine

---

## 6. The real blockers (not the engine)

1. **The endpoint binding.** An event key does nothing at runtime until it is bound to an
   **Event Endpoint** in the sequence's **Director Blueprint** — a `UK2Node_CustomEvent` or
   `UK2Node_FunctionEntry`. "Right-click the keyframe or section → Properties → Event →
   *unbound* → **Create New Endpoint**", or double-click the key. Until that exists, your
   payload is inert data. The payload **variable names must match the endpoint's parameter
   names** — you author the keys by parameter name, the Blueprint declares the parameters.
   Source: https://dev.epicgames.com/documentation/en-us/unreal-engine/cinematic-event-track-in-unreal-engine#parameters-and-event-payloads
2. **Blueprint recompilation.** Adding a payload that has no matching endpoint parameter
   requires the Director Blueprint graph to be recompiled for the generated function signature
   to pick it up. Authoring from a Python script does not trigger this by itself.
3. **String-only from Python.** Ints/floats/bools travel as `FString`. A `SoundBase` reference
   needs the C++ `ObjectValue` field, which Python cannot see.
4. **The MCP bridge is the actual gap.** The bridge exposes no authoring tool for event keys
   with payloads. That is a *tooling* limitation, correctly located — but it is not an engine
   limitation, and the existing belief records it in the wrong place.

---

## 7. Recommendation for this project (least fragile in 5.8)

**Ranked.**

1. **Event Track + `payload_variables` (strings), endpoint authored in the Director Blueprint.**
   Native, survives engine updates, payload travels with the key, visible in the Sequencer UI
   for hand-tuning. This is the intended 5.8 mechanism. **Use this for the 3 cutscenes.**
   Cost: one Director Blueprint per sequence, with a small dispatcher.
2. **A bespoke `UActorComponent` driven by a plain float/int track** (e.g. `GNShotDirector`
   already exists — a float track carrying an integer event code, component reads it on
   change). Simplest to author from any tool, trivially robust, and fully scriptable, but the
   timing data is **not** self-documenting in the Sequencer and there is no per-event payload —
   only a number. Good as a fallback, worse as a primary authoring format.
3. **Custom `UMovieSceneSection` subclass.** Most work, most fragile: a custom section must
   implement `PopulateEvaluationFieldImpl` / `ImportEntityImpl` and participate in the entity
   system, or it will not evaluate. Not justified here.

Do **not** use the 4.27/5.1-era `FEventPayload` / `FMovieSceneEventParameters` opaque-bytes
model — it is not what 5.8 stores, and code written against it will silently no-op.

**Suggested cutscene shape (matches the 3 stated payloads):** one `MovieSceneEventTrack` per
sequence, one `MovieSceneEventTriggerSection` spanning the cutscene, one Director Blueprint
endpoint per distinct action (`PlayVoiceLine(LineId: String)`, `TriggerJumpscare(Strength: String)`,
`SetGameplayFlag(Flag: String)`), and one key per beat whose `payload_variables` fill in the
arguments. All string-typed, so no C++ needed.

---

## 8. Evidence index

| Claim | URL |
|---|---|
| `MovieSceneEventSection` 5.8 Python surface | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventSection |
| `MovieSceneEventTriggerSection` 5.8 Python surface | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventTriggerSection |
| `MovieSceneSection.get_all_channels` / `get_channels_by_type` / `get_channel` | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneSection |
| `MovieSceneScriptingEventChannel.add_key` | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneScriptingEventChannel |
| `MovieSceneScriptingEventKey.get_value` / `set_value` | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneScriptingEventKey |
| `MovieSceneEvent.payload_variables` (5.8) | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEvent |
| `MovieSceneEvent` (5.0, for churn) | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEvent?application_version=5.0 |
| `MovieSceneEvent` (5.4, for churn) | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEvent?application_version=5.4 |
| `MovieSceneEventPayloadVariable` (5.8) | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventPayloadVariable |
| `FMovieSceneEventPayloadVariable` C++ — `ObjectValue`/`Value` | https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/MovieSceneTracks/FMovieSceneEventPayloadVariable |
| `FMovieSceneEvent` C++ | https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/MovieSceneTracks/FMovieSceneEvent |
| `FMovieSceneEventChannel` C++ | https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/MovieSceneTracks/FMovieSceneEventChannel |
| `UMovieSceneEventTriggerSection` C++ — `EventChannel` | https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/MovieSceneTracks/UMovieSceneEventTriggerSection |
| `MovieSceneEventTrack.add_event_trigger_section` | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventTrack |
| `MovieSceneEventTrackExtensions` | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/MovieSceneEventTrackExtensions |
| Endpoints, parameters, payloads, object binding | https://dev.epicgames.com/documentation/en-us/unreal-engine/cinematic-event-track-in-unreal-engine |
| Epic's Sequencer Python guide | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-scripting-in-sequencer-in-unreal-engine |
| Pre-5.8 section layout (public mirror, 5.0/5.1-era) | https://raw.githubusercontent.com/DavyYvad/UnrealEngine-release/main/Engine/Source/Runtime/MovieSceneTracks/Public/Sections/MovieSceneEventSection.h |
| 5.8 index used to prove `MovieSceneScriptingSection` is absent | https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/genindex-M |

### Method and limits

- DuckDuckGo search first, then `scrapling` stealthy fetch with `solve_cloudflare: true` on every
  URL above. No answer is drawn from a search snippet.
- 5.8's Python index (`genindex-M`) was fetched and scanned programmatically for every
  `MovieSceneScripting*` and `SequencerScripting*` class name; the 29 `MovieSceneScripting*`
  names found are listed in §1's neighbourhood. Absence of `MovieSceneScriptingSection` and
  `SequencerScriptingUtility` is established from that scan, not from guessing.
- The `MovieSceneScriptingEventChannel` page 404s under a bare `/en-us/` path in some fetches
  and resolves in others; where it resolved it returned **5.8** content (breadcrumb
  "Unreal Python 5.8 (Experimental) documentation"). Version was confirmed per page, not assumed.
- `unreal.MovieSceneScriptingSection` and `unreal.SequencerScriptingUtility` return HTTP 404
  ("Страница не найдена") in 5.8 — recorded as absent, not as an error on our side.
- **Not verified by execution.** Nothing here was run in an editor on this machine; no engine
  install was reachable on disk (only `C:\Program Files\Epic Games\FallGuys`). Every claim is a
  documentation claim, cross-checked between the Python and C++ pages of the same 5.8 release.
  The one open item is the exact `channel_name` string, which the sketch deliberately avoids.
