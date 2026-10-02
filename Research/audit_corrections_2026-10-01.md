# Two corrections to the 8-lane audit, and one of them stops a future "fix"

`menu_verbs_audit_2026-10-01.md` and `rt_dlss_hdr_evidence_2026-10-01.md` are
excellent and mostly right. Two of their claims do not survive reading the source.
Both matter, because one of them would have had an agent delete a deliberate design
decision.

## 1. ⛔ "SR preset 12 is actively overwritten to 0" — DELIBERATE, documented, and correct

The audit reported, correctly as a *measurement*:

> all 280 [now 124] created features report `NGXDLSSPreset=Default(0)`, never 12,
> matching `GNGameUserSettings.cpp:1033`

It did not read the comment directly above that line, which says:

> **⛔ CONSEQUENCE OF THE PRECEDENCE FIX, STATED PLAINLY.** Before it, this write
> lost to `Config/DefaultEngine.ini r.NGX.DLSS.Preset=12` at 0x05 and the
> effective preset stayed 12 (`NightWithGrandpa.log:2525`). It now lands, so a
> player who opens the menu and picks the DLSS row gets preset 0 - per-mode
> model, chosen by the plugin - instead of a forced Ultra Performance model. That
> is this class's documented position (see the EDLSSPreset block), not a new one,
> and **the shipped default for a player who never opens the menu is untouched at
> 12** because the project config still owns the cvar until the player takes it
> over.

**So this is not a bug and must not be "fixed".** The intent is:

| player | effective `r.NGX.DLSS.Preset` |
|---|---|
| never opens the menu | **12** (Ultra Performance, from project config) |
| opens the menu and picks a DLSS row | **0** (per-mode, plugin-chosen) |

The runtime measurement is consistent with that, not in conflict with it — a session
that has touched the menu shows 0, and that is the design. The genuine open question
is narrower: **has a fresh player who never opens the menu actually been observed at
preset 12?** That is a log to check, not a line to change.

The `EDLSSPreset` block it references is the authority; read that before touching
anything here.

## 2. "All six `SetPeeking` call sites are in tests" — wrong, and the conclusion survives anyway

Measured on the real path (`Source\GrandpaNight\Character\GNCharacter.cpp`, which is
**not** `Source\GrandpaNight\GNCharacter.cpp` — an earlier probe of mine used the
wrong path and reported the file missing):

| file | `SetPeeking` sites |
|---|---|
| `Character\GNCharacter.cpp` | **7** — lines 560, 759, 815, 906, 936, 964, 1416 |
| `Tests\GNFearToolsTests.cpp` | 6 |
| `Character\GNCharacter.h` | 2 |

Read in context, **all seven in-game sites are internal releases**, every one of them
`SetPeeking(false)`:

- `:560` — peek duration expired
- `:759` — released when the flashlight input goes idle
- `:815` — released when the flashlight turns on
- `:906` — released when the listening/active state takes over
- `:936` — the definition of `SetPeeking` itself
- `:964` — belt-and-braces when a Blueprint sets it before a light is assigned
- `:1416` — released on death/teardown, deliberately before the flashlight line so
  the two read in the order the player experienced them

**Nothing calls `SetPeeking(true)`.** So the audit's *conclusion* — the verb is fully
built and tested, and a player cannot reach it — **stands**, and the header's stated
reason for not binding it ("a Controls tab would render a stray row") is confirmed
stale: `EGNMenuScreen` has four members and no Controls tab.

What binding it actually requires, which is why it has stayed undone:

1. a new action in the project's input mapping asset and `Config\DefaultInput.ini`;
2. an entry in the input-action enum;
3. a `BindAction` in the character (which would take the count from 11 to 12);
4. a handler calling `SetPeeking(true)` on press and `false` on release;
5. a test asserting the binding exists — **there is currently no test that asserts
   any binding at all**, which is why this class of gap survives a green suite.

## The pattern, for the fourth time today

Both errors are the same shape, and it is the project's own documented trap:

> **read the comment above an assertion before you change the code**

Item 1 is the canonical case: a measurement of a line, without the paragraph above it
that explains why the line is correct. Item 2 is a count taken over the wrong path
because the probe assumed a file location instead of looking.

And both audits were otherwise careful — controls, caveats, explicit `UNVERIFIED`.
The failure is specific and narrow: **a claim about a line, made without the lines
around it.**