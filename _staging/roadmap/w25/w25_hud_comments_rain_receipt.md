# W25-L3 receipt — HUD stale comment pointers + difficulty-driven rain masking

Lane W25-L3, branch `main`, HEAD `d7c8b3b`. Scope: the four stale comment pointers named in
`_staging/roadmap/w24/audits/hud_clock_opacity.md` §1.5 / §4.2 and the rain-masking preset
consumer named in `_staging/roadmap/w24/audits/difficulty_status.md` §7.3 residual 1.
No build, no editor, no PIE, no commit (lane rules). Files edited: only the owned set
(`GNHudWidget.h`, `GrandpaNightGameMode.h`, `GrandpaNightGameMode.cpp`,
`Tests/GNDifficultyTests.cpp`, this receipt).

## Task 1 — HUD clock stale comment pointers (comments only)

Each target was re-verified in the current tree before the edit.

| Source comment | Before | After (final tree) | Verified target in final tree |
|---|---|---|---|
| `Source/GrandpaNight/GNHudWidget.h:340` | `GrandpaNightGameMode.h:668` | `GrandpaNightGameMode.h:752` | `GrandpaNightGameMode.h:752` — `float HudClockOpacity = 0.5f;` |
| `Source/GrandpaNight/GNHudWidget.h:341` | `GrandpaNightGameMode.cpp:3185` | `GrandpaNightGameMode.cpp:3467` | `GrandpaNightGameMode.cpp:3467` — `Widget->SetClockOpacity(HudClockOpacity);` (inside `EnsureHudWidget`) |
| `Source/GrandpaNight/GrandpaNightGameMode.h:737` (was `:724`) | `GDD.md:43` | `GDD.md:93` | `GDD.md:93` — `5. **Дожить:** фаза 1 — дойти до подъезда (любое время); …` (`:43` is inside the 7.1.4 audio note, confirmed by reading `GDD.md:42-45`) |
| `Source/GrandpaNight/GrandpaNightGameMode.h:745` (was `:732`) | `GrandpaNightGameMode.cpp:3140` | `GrandpaNightGameMode.cpp:3436` | `GrandpaNightGameMode.cpp:3436` — `void AGrandpaNightGameMode::EnsureHudWidget()` |

**Line-number note.** The audit's targets (`GrandpaNightGameMode.h:739`,
`GrandpaNightGameMode.cpp:3449`, `GrandpaNightGameMode.cpp:3418`) were correct for the
pre-edit tree at `d7c8b3b`. Task 2's edits landed in the same two files and shifted the
targets: `HudClockOpacity` 739 → 752 (+13 lines in the header: forward declaration + expanded
DEFEND comment + new helper declaration), `EnsureHudWidget` 3418 → 3436 and `SetClockOpacity`
3449 → 3467 (+18 lines in the cpp: 2 includes, 13-line helper, +2 comment lines and +1 call
line in `BeginPlay`). All three comments were re-measured against the post-edit tree with
`grep -n`, so the numbers written are the actual current lines, not the pre-edit values.

Exact edits:

```diff
--- GNHudWidget.h
-	 * its CDO property `HudClockOpacity = 0.5f` (GrandpaNightGameMode.h:668)
-	 * at widget creation (GrandpaNightGameMode.cpp:3185). UI_SPEC.md:126 asks
+	 * its CDO property `HudClockOpacity = 0.5f` (GrandpaNightGameMode.h:752)
+	 * at widget creation (GrandpaNightGameMode.cpp:3467). UI_SPEC.md:126 asks

--- GrandpaNightGameMode.h
-	 * the player is being timed against (GDD.md:43 — Phase 1 is "any time").
+	 * the player is being timed against (GDD.md:93 — Phase 1 is "any time").
-	 * (GrandpaNightGameMode.cpp:3140). So L_FactoryNight's Phase 2 clock would
+	 * (GrandpaNightGameMode.cpp:3436). So L_FactoryNight's Phase 2 clock would
```

`HudClockOpacity = 0.5f` (`GrandpaNightGameMode.h:752`) is unchanged; no runtime code in
`GNHudWidget.h` or the clock path was touched.

## Task 2 — rain masking reads the persisted difficulty preset

### New code at the call site (`GrandpaNightGameMode.cpp:710-721`, `BeginPlay`)

```cpp
	// The DEFEND lane's one pushed value: rain masking. The difficulty preset
	// owns the number when a settings object exists; RainMaskingFactor is the
	// no-settings fallback. Pushed rather than polled, so a preset change takes
	// effect through the same one assignment instead of two owners of one
	// number.
	if (PlayerCharacter)
	{
		PlayerCharacter->SetRainMaskingFactor(
			ResolveRainMaskingFactor(UGNGameUserSettings::GetGNSettings(), RainMaskingFactor));
	}
```

### Pure seam (`GrandpaNightGameMode.cpp:692-704`, declared `GrandpaNightGameMode.h:248`)

```cpp
float AGrandpaNightGameMode::ResolveRainMaskingFactor(
	const UGNGameUserSettings* Settings, float Fallback)
{
	// No settings object — commandlet, dedicated server, headless fixture:
	// keep the GameMode's authored fallback (0.75, Normal's column). With
	// settings, the persisted difficulty selection owns the number.
	if (Settings == nullptr)
	{
		return Fallback;
	}
	return UGNDifficultyProfile::GetPresetRef(Settings->GetDifficultyPreset()).RainMaskingFactor;
}
```

Header declaration (public, in the DEFEND block):

```cpp
	/** The rain-masking multiplier BeginPlay pushes at night start: the
	 *  preset's RainMaskingFactor when Settings exists, else Fallback (the
	 *  RainMaskingFactor UPROPERTY above). Pure and public so a test can pin
	 *  the wiring without a world. */
	static float ResolveRainMaskingFactor(const UGNGameUserSettings* Settings, float Fallback);
```

### Includes / declarations added

- `GrandpaNightGameMode.cpp:17-18`: `#include "GNGameUserSettings.h"`,
  `#include "GNDifficultyProfile.h"` (the file had neither; it previously referenced
  `UGNDifficultyProfile` only in a comment at `:1098`).
- `GrandpaNightGameMode.h:32`: forward declaration `class UGNGameUserSettings;` (only a
  pointer parameter in the header, so the complete type is not needed there).

### Semantics and ownership

- `UGNGameUserSettings::GetGNSettings()` is null-guarded at the source
  (`GNGameUserSettings.cpp:828-844` returns null when `GEngine == nullptr`), so the call is
  safe in commandlets/headless fixtures.
- Settings object exists → `GetDifficultyPreset()` → `UGNDifficultyProfile::GetPresetRef(...)`
  → `.RainMaskingFactor`: Easy 0.60 / Normal 0.75 / Horror 0.85 / Nightmare 0.95
  (`GNDifficultyProfile.cpp:43`, `:95`, `:138`, `:181`).
- Settings object null → the GameMode's `RainMaskingFactor` UPROPERTY is the fallback; its
  default stays `0.75f` (`GrandpaNightGameMode.h:242`), the Normal column, so behaviour is
  identical to today on both branches when difficulty is Normal / unset.
- Pattern note: `GNThreat.cpp:1596-1612` resolves null settings via
  `GetDefaultDifficulty()` (Normal) because it has no GameMode-owned fallback property. Here
  the brief requires keeping the `RainMaskingFactor` UPROPERTY as the null-settings fallback,
  so the ternary returns the property unchanged on null and the preset's value otherwise.
  The property default (0.75) equals `GetPresetRef(GetDefaultDifficulty()).RainMaskingFactor`,
  so the two routes agree today.
- Comments updated to describe the single owner: the DEFEND block comment and the
  `RainMaskingFactor` doc comment (`GrandpaNightGameMode.h:220-242`) and the call-site
  comment (`GrandpaNightGameMode.cpp:710-715`). The old wording ("A future difficulty preset
  writes RainMaskingFactor", "RAIN MASKING HAS ONE OWNER … THIS CLASS") is replaced.

## Other `RainMaskingFactor` readers (grep over `Source/`)

- `Source/GrandpaNight/GrandpaNightGameMode.h:242` — property declaration, fallback only.
- `Source/GrandpaNight/GrandpaNightGameMode.cpp` — resolution helper `:702`, comments, and
  the BeginPlay push `:719-720`. No other reader in the file.
- `Source/GrandpaNight/Character/GNCharacter.{h,cpp}` — neutral receiver: own default `1.0f`
  (`GNCharacter.h:1355`), `SetRainMaskingFactor` clamps 0..1 (`GNCharacter.cpp:2137-2142`),
  consumed in `ComposeFootstepLoudness` (`GNCharacter.cpp:2436-2446`) and landing noise
  (`:1215`). Unchanged.
- `Source/GrandpaNight/GNDifficultyProfile.{h,cpp}` — table column, 0.0f placeholder
  default; values 0.60/0.75/0.85/0.95. Not owned; untouched.
- `Source/GrandpaNight/Tests/GNDefendTests.cpp:786,987,1089` — reads
  `GetDefault<AGrandpaNightGameMode>()->RainMaskingFactor` as the Normal rain factor
  (expects 0.75). Property default kept 0.75 → unaffected.
- `Source/GrandpaNight/Tests/GNDifficultyTests.cpp:243-244` — asserts
  `Normal.RainMaskingFactor == Mode->RainMaskingFactor` (0.75). Unchanged, still true.
- `Source/GrandpaNight/Tests/GNDifficultyTests.cpp:643,764` — comments referring to the
  GameMode-owned `RainMaskingFactor` as the count/sweep exclusion; no assertion change
  needed (still a GameMode property excluded by name from the AGNThreat sweep).
- `Source/GrandpaNight/Tests/GNDefendTests.cpp:962,1065` — examples/recipes, no code change.

## Test added

Yes — one focused no-world test in `Source/GrandpaNight/Tests/GNDifficultyTests.cpp`
(new lines ~1099-1151):

`GrandpaNight.Difficulty.RainMaskingFactorWiring` (`FGNRainMaskingFactorWiring`)

- asserts the GameMode fallback default equals Normal's rain column (0.75);
- asserts `ResolveRainMaskingFactor(nullptr, Fallback) == Fallback` (null-settings fallback);
- constructs `UGNGameUserSettings` with transient package (same pattern as the existing
  selection test at `GNDifficultyTests.cpp:974`), selects each of Easy/Normal/Horror/Nightmare
  via `SetDifficultyPreset`, and asserts the seam returns that preset's `RainMaskingFactor`;
- asserts the preset wins over a deliberately different fallback (`0.10f`) when settings
  exist.

It does not call `GetGNSettings()` (no real settings file touched), needs no world, no
GameMode instance beyond `GetDefault<AGrandpaNightGameMode>()`, and carries a SABOTAGE recipe
in its doc comment. Expected suite roster effect: +1 test in both populations
(`-nullrhi` and RHI); not yet measured because this lane does not build or run the suite.

## Verification performed

- `grep -n` re-measured all four comment targets in the post-edit tree:
  - `GrandpaNightGameMode.h:752: float HudClockOpacity = 0.5f;`
  - `GrandpaNightGameMode.cpp:3436: void AGrandpaNightGameMode::EnsureHudWidget()`
  - `GrandpaNightGameMode.cpp:3467: Widget->SetClockOpacity(HudClockOpacity);`
  - `GDD.md:93` holds «фаза 1 — дойти до подъезда (любое время)».
- `git diff` on the four owned files reviewed; only intended changes present (other files in
  `git diff --stat` belong to concurrent lanes and were not touched by this lane).
- `grep -rn RainMaskingFactor` / `grep -rn ResolveRainMaskingFactor` over `Source/` reviewed
  above.

## Risks / residuals

- **UNVERIFIED (by design):** no compile, UHT pass, link, or suite run by this lane. The new
  static method, includes, forward declaration and test are checked by reading only. A merged
  build + suite must confirm compilation and the new test's green status (and sabotage revert
  if the gate lane runs it).
- Comments in **non-owned** files still cite old line numbers/Semantics:
  `GNDifficultyProfile.h:77,105,157-159` (`GrandpaNightGameMode.h:234`, `:230-234`),
  `GNDifficultyProfile.cpp:95` (`GrandpaNightGameMode.h:234`), and the existing test label at
  `GNDifficultyTests.cpp:243` (`GrandpaNightGameMode.h:234`). Left untouched per ownership
  and scope; `RainMaskingFactor` itself is now at `GrandpaNightGameMode.h:242`.
  `GNDifficultyProfile.h` comments calling the property "the one shipped number" still
  describe its default (0.75) accurately; only line pointers drifted.
- Rain masking is resolved once at `BeginPlay`, same as the threat's own difficulty
  application; there is no mid-night difficulty-change path in the product, so no re-push
  path is added.
- The `GetGNSettings()` call inside `BeginPlay` is the same no-argument accessor
  `AGNThreat::ApplyDifficultyProfile()` already calls from BeginPlay; its GEngine guard is
  unchanged.
