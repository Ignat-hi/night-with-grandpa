### 6.8 The fixed build, verified from a fresh process

Everything in 6.4 was measured on the **pre-fix** binary. This is the same gate re-run against the
archive the fix produced: rebuilt Shipping, recooked, re-archived, and the archived executable's hash
checked against the one the build emitted, so "the fix is in the archive" is a hash rather than a hope:

```
built   487615C3FB7EA4DAD780EF1BA6B20DBD50383259468A9B2C67FC702610411D64
archive 487615C3FB7EA4DAD780EF1BA6B20DBD50383259468A9B2C67FC702610411D64   identical=True
```

(`BuildCookRun` exit 0, 108 s, `BUILD SUCCESSFUL`, `_staging/w45_buildcookrun_beta0h.log`; the run was
made with `HTTP_PROXY`/`HTTPS_PROXY`/`ALL_PROXY` **removed** from the process and
`NO_PROXY=127.0.0.1,localhost,::1,[::1]` - without that, staging dies on the Zen probe a second time,
4.3.)

The whole gate, one fresh process, `_staging/w45_beta_probe.ps1 -Tag betafix1`:

```
## window=9242560 found_after=3s pid=20112
## foreground_is_game=True
## wake t=0s title_text_px=2055 px_changed_vs_prev=n/a
## wake t=2s title_text_px=2055 px_changed_vs_prev=19007
## image bg=37 bands=149-149;166-195;198-227;235-265;
## rows_client=3
##   row[0] client 135..164
##   row[1] client 167..196
##   row[2] client 204..234
## hover Play=90,4 (64 slab / 90 hovered / 44 pressed)
## CLICK Play at client=(400,150) screen=(720,306) foreground=True
## after_click t=0s title_text_px=0
## FRONT_END_CLOSED_AT=0s
## after_W px_changed=174941 title_text_px=0
## NIGHT_RUNNING (input moved the view)
## after_esc title_text_px=2055 image bg=35 bands=149-149;166-195;198-227;235-265;297-298;
## PAUSE_MENU_BACK (the widget was hidden, not destroyed)
## pause_rows=3
## resume_row_hover_lum=87,5
## after_resume_click title_text_px=0
## PAUSE_ROUNDTRIP_OK (hidden -> shown -> hidden)
## night t=0s   title_text_px=0 px_changed_vs_prev=n/a
## night t=20s  title_text_px=0 px_changed_vs_prev=70303
## night t=40s  title_text_px=0 px_changed_vs_prev=70971
## night t=60s  title_text_px=0 px_changed_vs_prev=71606
## night t=80s  title_text_px=0 px_changed_vs_prev=71918
## night t=100s title_text_px=0 px_changed_vs_prev=14988
## night t=120s title_text_px=0 px_changed_vs_prev=69714
## ... (19 samples, every 20 s, every one of them non-zero)
## night t=360s title_text_px=0 px_changed_vs_prev=72660
## alive=True dir=E:\GNight\_staging\w45_betafix1
```

**What each gate is worth.**

- `title_text_px` is the count of pixels brighter than 180 in the title's own box
  (`x 40..340, y 55..130`). It measured **2055** with the front end up and **0** after the click, and
  the transition happened inside the first 2 s sample - `FRONT_END_CLOSED_AT=0s`. Before the fix the
  same number stayed at **2055** after the same click, which is the entire defect in one field.
- The pre/post luminance cross-check is a **second instrument** (PIL, not the script's C#):
  with the front end up the frame is a flat veil (**mean 42.68**, p99 64, and **876 408 of 876 408**
  sampled pixels above 20); after `Играть` it drops to **mean 4.73** with **3 197** pixels above 20.
  The veil is gone, and it is gone as a measurement, not as an opinion.
- `Esc` puts it back: **mean 40.78**, again **876 408** pixels above 20, `title_text_px=2055`,
  `PAUSE_MENU_BACK`. The first row of the returned page hovers at **87,5**, clicking it clears the
  screen again (`title_text_px=0`) - `PAUSE_ROUNDTRIP_OK`, hide -> show -> hide on one widget.
- **The page is the pause page, and this is eyes-gated, not inferred.** `esc1.png` shows eyebrow
  `Пауза`, title `Ночь с Дедом / Night with Grandpa`, and rows **`Продолжить` / `Настройки` /
  `Бросить ночь`**; `hover.png`, captured two seconds earlier in the same process, shows eyebrow
  `1979` and rows **`Играть` / `Настройки` / `Выход`**. Two pages, one widget - which is what
  `ShowPage` was wired for (6.4, decision 14). Clicking row 0 could not prove this on its own, because
  `Играть` would also have closed the menu; the labels can.
- The night is **alive for the full 360 s**: 19 samples, every one changing 13 056-73 023 pixels
  against the previous sample, `alive=True` at the end, no exit. The lower samples (t=100, 140, 220)
  are the moments the view was steadiest; nothing is frozen.

**Two things this run does NOT claim.**

1. **No subtitle was observed.** `subtitle_band_text_px=0` in all 19 night samples (band
   `x 200..1080, y 600..700`, threshold 200). That is an absence of evidence, not evidence of a
   broken subtitle path: the intro cutscene's four voice lines fire from `BeginPlay`, i.e. **while the
   front end is still up**, so a night sampled after the front end closes begins after them. The
   earlier PIE receipt proves subtitle drawing with sub-0.2 ms drift (`Research/evidence/
   pi_parknight_cutscene_2026-10-01.md`); **the packaged build's subtitle drawing is `UNVERIFIED`.**
2. **Nobody has listened to the audio.** The 44 WAVs are staged and intact (6.1) and the PIE receipts
   log `played=1`, but a human has not heard the packaged build. `UNVERIFIED` by ear.

**The night is dark, and that is the design, not a render failure.** With the torch off, the park at
the authored start measures mean **4.73/255** - close to black on a monitor - because the flashlight
is created at `SetIntensity(0.0f)` (`GNCharacter.cpp:58`) and `F` is what turns it on
(`GNCharacter.cpp:240`). The world behind the front end is visibly lit (`hover.png`: a stone wall, a
paved ground, trees, and a warm lamp glow at the left edge), so the renderer is drawing full geometry;
what a player sees on the first frame after `Играть` is a dark park with a torch in hand. That is a
deliberate horror opening, and it is also the one place where a first-time player can believe the game
has failed to load - so the beta note says "press `F`".
