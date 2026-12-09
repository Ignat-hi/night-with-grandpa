# Web verification — w19 external claims

Lane: web-verify (read-only). Date: 2026-12-09. Engine under test: UE 5.9.
Method note: this host's `WebSearch` tool returned empty result shells for every query, and
direct search-engine HTML endpoints (DuckDuckGo light, Bing, Brave, Mojeek, Google) returned
bot challenges or 403. All discovery therefore ran through DuckDuckGo's HTML endpoint via the
Jina reader proxy (`r.jina.ai`), and all page content was fetched through the same reader.
`dev.epicgames.com` API-reference paths consistently redirected to the 5.9 documentation hub;
Epic-hosted API pages on `docs.unrealengine.com` (5.3) were used where the 5.9 path would not
render. This is a rendering limitation of the harness, not a source failure — every URL below
was fetched, not quoted from a snippet.

---

## Summary

1. `-skipzenstore` is **CONFIRMED** as a documented cook-commandlet option in Epic's own Zen
   Storage Server documentation. `-AdditionalCookerOptions` is **PARTIAL**: Epic documents the
   "Additional Cooker Options" Project Launcher field and its automation-tool plumbing, but no
   fetched Epic page spells the literal UAT switch `-AdditionalCookerOptions=`; the local UE 5.9
   `ProjectParams.cs` remains the authority for that spelling.
2. MetaSound runtime inputs are set through the audio component's parameter API —
   `UAudioComponent::SetFloatParameter(FName, float)` ("Sets a named Float") plus the
   `IAudioParameterControllerInterface` family — **CONFIRMED** for float/bool/int on Epic's API
   pages, with `SetTriggerParameter` confirmed only at the interface-declaration level
   (third-party SDK dump) and as the Blueprint node "Execute Trigger Parameter" in Epic's 5.9
   Quick Start. Cooking does **not** require the MetaSound directory as long as every MetaSound
   is reachable by hard reference; unreferenced assets are skipped, so a C++-string-only load
   does require `+DirectoriesToAlwaysCook` — **CONFIRMED**, and it matches the project's own
   measured pakdiff lesson.
3. The mixer renders each submix's mixed buffer at the hardware output channel configuration and
   downmixes sources into a submix's format — **CONFIRMED** for the D2 premise (a 12-channel
   signal cannot reach a 2-channel endpoint), with the caveat that Epic's pages describe the
   *output width* and *source→submix* downmix rather than using the literal phrase
   "submix width is downmixed to device width".

---

## Findings

### 1. UE 5.9 cooker: `-SkipZenStore` / `-AdditionalCookerOptions`

1. **Claim:** `-skipzenstore` is a supported cook-commandlet option that bypasses Zen cooked-output
   storage and writes loose files instead.
   **Verdict: CONFIRMED.**
   **Sources:** Epic, *Using Zen Storage Server as Cooked Output Store for Unreal Engine*
   (https://dev.epicgames.com/documentation/en-us/unreal-engine/using-zen-storage-server-as-cooked-output-store-for-unreal-engine).
   **Support (direct evidence):** the page's command-line section documents `-skipzenstore` as a
   cook commandlet option — "run a cook to loose files on the filesystem instead of storing them in
   Zenserver". The same page documents `-ZenDataPath=<path>` and `-LocalDataCachePath=<path>`.
   **Confidence:** high.

2. **Claim:** `-AdditionalCookerOptions` is a supported BuildCookRun/UAT path for forwarding extra
   arguments to the cooker.
   **Verdict: PARTIAL.**
   **Sources:** Epic, *Build Operations: Cooking, Packaging, Deploying, and Running Projects*
   (https://dev.epicgames.com/documentation/unreal-engine/build-operations-cooking-packaging-deploying-and-running-projects-in-unreal-engine?lang=en-US);
   Epic issue tracker UE-196267 (https://issues.unrealengine.com/issue/UE-196267);
   third-party UAT usage in public repos (JanSeliv/Bomber, ishtms/OpenPocketBaseSDK) via grep.app
   (https://grep.app/search?q=AdditionalCookerOptions).
   **Support:** Epic's Build Operations page documents the Project Launcher field — "If you have
   any game-specific command lines to add, you can expand the Advanced Settings and add the
   arguments to the Additional Cooker Options", with `-nomcp` as the example. Epic's issue tracker
   UE-196267 states that the automation tool "adds these to AdditionalBuildOptions and
   AdditionalCookerOptions", names `CookCommand.Automation.cs` as the consumer, and reports a
   quoting bug in `AdditionalCookerOptions`. Third-party tooling passes it in the exact composed
   form the project uses: `'-AdditionalCookerOptions=-SkipZenStore'`.
   **Interpretation:** the *field* and the *automation-tool plumbing* are Epic-documented; the
   literal command-line spelling `-AdditionalCookerOptions=` is not shown on any fetched Epic page.
   **Confidence:** medium-high that the path is real and supported in practice; the exact switch
   spelling rests on the local engine source and third-party usage, not an Epic doc page.

3. **Claim (case form):** the project's capitalised `-SkipZenStore` is equivalent to Epic's
   documented lowercase `-skipzenstore`.
   **Verdict: CONFIRMED in practice, not by explicit documentation.**
   **Sources:** Epic Zen page (lowercase); hxhb/HotPatcher `FlibHotPatcherCoreHelper.cpp:818`
   appending `-SkipZenStore`; UnrealDirective/DirectiveUtilities `run-unix.sh:168`
   (`-skipzenstore`) and `run-windows.ps1:200`; ishtms/OpenPB `-AdditionalCookerOptions=-SkipZenStore`.
   **Support:** working public tooling uses both spellings against UAT/cook, which corroborates
   the engine's case-insensitive parameter parsing. No fetched page states case-insensitivity in
   words. **Confidence:** medium (practice-level, not documentation-level).

### 2. MetaSound parameter binding and cook registration

4. **Claim:** a C++ caller sets named MetaSound graph inputs on the audio component, not on the
   `UMetaSoundSource` asset.
   **Verdict: CONFIRMED for Float/Bool/Int; PARTIAL for Trigger/String/Object at the
   `UAudioComponent` override level.**
   **Sources:** Epic API, `UAudioComponent`
   (https://docs.unrealengine.com/5.3/en-US/API/Runtime/Engine/Components/UAudioComponent/);
   Epic, *MetaSounds Quick Start* (https://dev.epicgames.com/documentation/unreal-engine/metasounds-quick-start);
   UE SDK header dump in VeroFess/PalWorld-Server-Unoffical-Api,
   `include/sdk/SDK/AudioExtensions_classes.hpp`
   (https://raw.githubusercontent.com/VeroFess/PalWorld-Server-Unoffical-Api/main/include/sdk/SDK/AudioExtensions_classes.hpp).
   **Support:** Epic's UAudioComponent API page lists `IAudioParameterControllerInterface` overrides
   `ResetParameters`, `SetBoolParameter`, `SetFloatParameter`, `SetIntParameter`, and describes
   `SetFloatParameter(FName InName, float InFloat)` as "Sets a named Float." The Quick Start shows
   the actual runtime pattern on the component returned by Spawn Sound: a Float input renamed
   "PawnSpeed" driven by the **Set Float Parameter** node (`In Name` = "PawnSpeed"), and a Trigger
   input renamed "Explode" driven by **Execute Trigger Parameter**. The SDK dump declares the full
   interface, including `void SetTriggerParameter(class FName InName);`,
   `void SetStringParameter(FName, const FString&);`, `void SetObjectParameter(FName, UObject*);`,
   the array variants, `SetParameters_Blueprint(TArray<FAudioParameter>&)`, and `ResetParameters()`.
   **Interpretation:** the correct C++ call is on the playing `UAudioComponent` (which implements
   the parameter interface), with the graph Input name as `FName`; `UMetaSoundSource` exposes the
   generator/parameter-transmitter plumbing (`CreateParameterTransmitter`, `InitParameters`,
   `IsParameterValid`) but not the per-instance named setters. The 5.3 API page does not list
   trigger/string/object among UAudioComponent's overrides, which is either a docs gap or a
   version difference from 5.9 — unresolved (see Missing evidence).
   **Confidence:** high for the mechanism; medium for the exact 5.9 override surface.

5. **Claim:** cooking requires the MetaSound directory in `DirectoriesToAlwaysCook` only when the
   MetaSounds are not reachable by reference.
   **Verdict: CONFIRMED.**
   **Sources:** Epic, *Cooking Content*
   (https://dev.epicgames.com/documentation/unreal-engine/cooking-content-in-unreal-engine);
   Epic forum thread *Cooking unreferenced assets*, Epic staff reply by Jamie_Dale
   (https://forums.unrealengine.com/t/cooking-unreferenced-assets/284378);
   community doc `ue-cook-additional-asset-dirs.md`
   (https://github.com/LuizinhoF/osplus/blob/main/docs/learnings/ue-cook-additional-asset-dirs.md).
   **Support:** Epic's Cooking Content page documents `-NoGameAlwaysCook` — "Don't include packages
   specified by the game in the cook" — establishing that a game-supplied always-cook list is part
   of a normal cook. The Epic forum reply: "By default such assets are not cooked and cannot be
   found at runtime"; asked whether Directories to Always Cook is the right mechanism, Jamie_Dale
   answered "yes, that is the correct thing to use if you need to always cook some content." The
   community doc states the rule plainly: "The cooker will then treat that path as a root and cook
   every asset under it regardless of map reachability", and "UE5 cooks by reachability from
   registered maps; non-map-referenced asset trees need explicit registration."
   **Local ground truth (direct evidence, read this session):** `Config/DefaultGame.ini:188-197`
   lists `/Game/Audio/MetaSound` under "NOT added on purpose: … four orphans with zero C++
   references" and carries four `+DirectoriesToAlwaysCook=(Path=...)` entries that do not include
   it. The file's own comment block (`:162-193`) records the measured consequence class: a cook
   follows hard references plus that list and "does NOT follow a path that exists only as a string
   literal in C++"; an earlier Shipping pak carried 265 of 658 authored assets and the game
   silently substituted.
   **Conclusion for the project:** with the four MetaSounds unreferenced and the directory
   omitted, they are not in the pak — which is intended today. The moment any MetaSound is loaded
   only through a C++ string path, the directory must be added to `+DirectoriesToAlwaysCook` or the
   packaged build will fail to find it silently.
   **Confidence:** high.

### 3. Platform mixer downmix to device width (D2)

6. **Claim:** the platform mixer renders at the device's channel count, so a 12-channel (7.1.4)
   signal cannot reach a 2-channel endpoint.
   **Verdict: CONFIRMED, with an interpretation caveat on wording.**
   **Sources:** Epic, *Audio Mixer Overview*
   (https://dev.epicgames.com/documentation/en-us/unreal-engine/audio-mixer-overview-in-unreal-engine);
   Epic, *Native Soundfield Ambisonics Rendering*
   (https://dev.epicgames.com/documentation/unreal-engine/native-soundfield-ambisonics-rendering-in-unreal-engine?lang=en-US).
   **Support (direct evidence):** Audio Mixer Overview, on each submix object's output: "This
   mixed buffer is mixed to the output channel configuration for the hardware. For example, for
   stereo output, this would be a 2-channel audio buffer. For 7.1 audio, it would be an 8-channel
   audio buffer. This mixed, interleaved audio is then fed through the submix's DSP effect chain
   to generate a final output." Also: "A master submix is created in the audio engine when the
   audio engine is initialized. The master submix is the root node of the submix graph." and "The
   output of the submix graph is the audio that is heard on audio hardware." Native Soundfield
   Ambisonics: "once sources are sent to a submix, they are downmixed to the format of that
   submix."
   **Interpretation:** Epic documents (a) every submix's mixed buffer is rendered at the hardware
   output channel configuration, and (b) sources are downmixed into the receiving submix's format.
   Together these mean a 12-channel source on a 2-channel device is downmixed and cannot reach the
   endpoint intact. Epic does not use the literal sentence "submix width is downmixed to device
   width"; that phrasing is a synthesis of the two documented behaviours, not a quotation.
   **Confidence:** high for the mechanism; high that the D2 premise holds on a 2-channel WASAPI
   endpoint.

---

## Contradictions

- **`-AdditionalCookerOptions` naming.** Epic documents the field ("Additional Cooker Options")
  and the automation-tool variable (`AdditionalCookerOptions` in UE-196267), but no fetched Epic
  page documents the literal UAT switch `-AdditionalCookerOptions=`. This is a documentation gap,
  not a contradiction; the local engine source and third-party tooling agree on the spelling.
- **UAudioComponent trigger setter.** The 5.3 API page lists only four
  `IAudioParameterControllerInterface` overrides on `UAudioComponent` (Reset/Bool/Float/Int),
  while the interface declaration (SDK dump) and the 5.9 Quick Start's "Execute Trigger
  Parameter" node imply a trigger setter is reachable from the same component. Most likely a
  version difference between 5.3 docs and the 5.9 engine; recorded as unresolved rather than
  resolved by assumption.

None of the fetched sources contradict the project's measured behaviour.

---

## Missing evidence

- **Literal Epic documentation of `-AdditionalCookerOptions=`** — UNVERIFIED. The switch spelling
  is corroborated only by Epic's issue tracker naming the variable, third-party UAT usage, and the
  project's local engine-source measurement.
- **Case-insensitivity of UE command-line parameters** — no fetched page states it; corroborated
  only by mixed-case usage in working public tooling and the project's measurement.
- **UE 5.9 API reference pages for `UAudioComponent` / `IAudioParameterControllerInterface`** —
  every `dev.epicgames.com/documentation/.../API/...` URL fetched redirected to the 5.9 docs hub.
  The API evidence above is from Epic's 5.3 API pages and a third-party UE SDK header dump.
  Whether the 5.9 override surface differs from 5.3 is UNVERIFIED.
- **Search-engine access** — `WebSearch` returned empty shells and direct engine endpoints were
  blocked; discovery depended on DDG-via-Jina. A source not indexed there could have been missed.

---

## Sources

- Kept: Epic, *Using Zen Storage Server as Cooked Output Store for Unreal Engine* — primary
  documentation of `-skipzenstore` and Zen output routing.
- Kept: Epic, *Build Operations: Cooking, Packaging, Deploying, and Running Projects* — primary
  documentation of the Additional Cooker Options field and the RunUAT invocation shape.
- Kept: Epic issue UE-196267 — Epic-operated tracker naming `AdditionalCookerOptions` and
  `CookCommand.Automation.cs`.
- Kept: Epic, *MetaSounds Quick Start* — shows the runtime Set Float Parameter / Execute Trigger
  Parameter pattern on the spawned audio component.
- Kept: Epic API, `UAudioComponent` (5.3 docs) — "Sets a named Float" and the overridden
  parameter functions.
- Kept: VeroFess/PalWorld SDK header dump — full `IAudioParameterControllerInterface` declaration
  with signatures (third-party dump of UE headers; corroborates, does not replace, Epic docs).
- Kept: Epic, *Cooking Content* — reference-traversal and `-NoGameAlwaysCook` evidence.
- Kept: Epic forum *Cooking unreferenced assets* (Jamie_Dale) — unreferenced assets are not
  cooked by default; Directories to Always Cook is the intended mechanism.
- Kept: osplus `ue-cook-additional-asset-dirs.md` — concise statement of the reachability rule
  and the `+DirectoriesToAlwaysCook` project-file form.
- Kept: Epic, *Audio Mixer Overview* — hardware-channel-config mixing and master-submix output.
- Kept: Epic, *Native Soundfield Ambisonics Rendering* — "once sources are sent to a submix, they
  are downmixed to the format of that submix."
- Kept: grep.app code index results (HotPatcher, ishtms/OpenPocketBaseSDK, JanSeliv/Bomber,
  UnrealDirective/DirectiveUtilities) — practical usage of both flag spellings.
- Rejected/deprioritized: forum thread *BuildCookRun Parameters, specifically "skip" variations* —
  no SkipZenStore content, partial list only. Forum *RunUAT BuildCookRun full command line
  options documentation?* — confirms no official docs exist but adds no parameter evidence.
  zentia/blog BuildCookRun.md — older UE4-era list, no Zen flags. Brave/Bing/Mojeek/Google
  results — bot challenges, unusable.

---

## Next steps

1. Confirm the literal `-AdditionalCookerOptions=` spelling against the local UE 5.9
   `ProjectParams.cs` (the project already measured it; this lane is read-only web and did not
   re-open the engine tree).
2. If a MetaSound is ever wired through a C++ string path, add `+DirectoriesToAlwaysCook=(Path="/Game/Audio/MetaSound")`
   in the same commit and re-run the pakdiff check — that is the exact failure class the ini's
   own comment documents.
3. If the exact 5.9 override list matters for the MetaSound wiring lane, read
   `AudioComponent.h` in `E:\fortnite\UE_5.9` rather than relying on the 5.3 API page.
