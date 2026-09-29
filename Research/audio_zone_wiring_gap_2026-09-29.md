# The four `ATT_GN_*` attenuation assets have no consumer — 2026-09-29

**Status:** documented gap, not a defect in the audio that the player hears.
Nothing is broken in-game because the runtime path does not use these assets.
This file exists so that `GNAudioDirector.cpp` can cite a real note instead of
carrying a comment that has quietly gone false, and so the next person does not
"solve" it twice.

## What is true on disk

Four `USoundAttenuation` assets exist, authored and read back by
`_staging/build/author_audio_zones.py`:

```
ATT_GN_Park_Open
ATT_GN_Factory_Open
ATT_GN_Tower_Close
ATT_GN_Home_Close
```

`author_audio_zones.py` reports `4 of 4 attenuation assets written AND read back
off the asset` on its last clean run (`_staging/audio_run_wave19e.log`), and the
assets are real: `USoundAttenuation` carries exactly one UPROPERTY, `Attenuation`
of type `FSoundAttenuationSettings` (`SoundAttenuation.h:452-459`).

They are **per-space**: how the tower shaft should sound from a fixed listener.

## Why the runtime does not use them

`UGNAudioDirector::ApplySpatialAttenuation` (`GNAudioDirector.cpp:1715`) builds a
`FSoundAttenuationSettings` **per play** and pushes it with
`UAudioComponent::AdjustAttenuation`. That is per-*voice*, and the radius is an
argument derived from the ear-mode distance tiers (Near 3600 / Close 1200, plus
the far and 2D cases). Four bands × four spaces would be 16 hand-maintained
assets to express the same thing that one function already derives.

Two properties make the runtime path strictly better here, not merely different:

1. **`AdjustAttenuation` reaches already-playing instances.** A voice that
   changes ear-mode mid-play updates its curve immediately. An asset assigned to
   the component would not.
2. **The 2D/neutral case is a deliberate five-field block.** A per-space asset
   has no representation for "this play is dry and must not inherit the room", so
   it cannot express the dry lanes at all.

## Why the zone table's `attenuation=` field does not wire them

`author_audio_zones.py` carries `attenuation="ATT_GN_Tower_Close"` etc. on each
zone, and preflight validates the name resolves (`author_audio_zones.py:1741`).
It is then reported and never assigned.

The exact mechanism, re-derived this session because the first account of it was
wrong: `stage4_zones` writes each zone with `_apply_zone_state(found, rs, iset, z)`
at `author_audio_zones.py:4410`, and that function sets `enabled`, `priority`,
the reverb effect and the decay — the four things an `AAudioVolume` actually
has. The zone's attenuation name survives only as a **report label**, the
`attenuation_hint=` key of the result dict at `author_audio_zones.py:4422`:

```python
made.append(dict(name=z["name"], level=lvl, how=how, size=size, centre=centre,
                 reverb=z["reverb"], volume=z["volume"], fade=z["fade"],
                 priority=z["priority"],
                 exterior_lpf=z["exterior_lpf"],
                 attenuation_hint=z["attenuation"],     # <- a LABEL, not an assignment
                 readback=readback))
```

So the name is threaded all the way into the results table and displayed, which
is what makes it read like a working field. Nothing between the zone definition
and this dict ever passes it to an actor, an asset, or a component.

The reason it cannot be wired here is a 5.8 API fact, and the script's own
header states it: **`AAudioVolume` has no `Attenuation` property in 5.8**, and
neither `bEnableInSpace` nor `Attenuation` exists on a reverb zone. A per-space
falloff would have to come from either:

- a **per-space sound asset** whose `USoundBase::AttenuationSettings`
  (`SoundBase.h:221-222`, a `TObjectPtr<USoundAttenuation>`) is set to the
  matching `ATT_GN_*` — which means four copies of each MetaSound family, one
  per space; or
- an **`UAudioComponent` placed in the level** with the asset assigned — which
  duplicates what the director already spawns per play.

Both are real options. Neither is free, and both are worse than the current code
for the voices the director plays. The assets remain correct and worth keeping
for the per-space sound-asset route, which is the one to take if a family ever
needs a genuinely space-specific curve.

## What this is NOT

- Not a hollow-asset problem. Unlike the earlier property-name miss that produced
  four empty `ATT_GN_*` shells (a shadow attribute via `setattr` instead of
  `set_editor_property`), these four serialise and read back real settings.
- Not a reverb problem. 9 of 9 reverb effects resolve to their volumes and the
  same run is clean.
- Not something a player would notice. The in-game falloff is the runtime one,
  and that works.

## The honest gap statement

Four correct, verified, **unreferenced** assets. The reason they are unreferenced
is an API limitation plus a design choice, both of which are defensible. The
consequence is that `attenuation=` in the zone table is a validated field with no
effect, which is exactly the kind of thing that reads like a bug six months from
now.

**Do not** "fix" this by assigning the assets to the `UAudioComponent`s the
director spawns — that reintroduces the stale-curve problem in point 1 above.
**Do** either delete the four assets and drop the `attenuation=` field, or take
the per-space-sound-asset route when a family needs it. Both are honest; leaving
them silently unused is not.
