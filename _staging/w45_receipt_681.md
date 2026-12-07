#### 6.8.1 A swallowed click is a foreground problem, not a menu problem

The same gate was run four times against the same binary on the same day, and the result was
**not** uniform: two runs closed the front end on the first click (`FRONT_END_CLOSED_AT=0s`,
`CLOSED_ON_ATTEMPT1_AT=0s`) and two did not close it at all - `betafix2` sampled 20 s of
`title_text_px=2056`, and `clickretry1` clicked twice and sampled 16 s, both negative. That had to be
explained before the beta could be called verified, because "the PLAY row sometimes does nothing" is a
shipping defect and "the harness lost the foreground" is not.

**What the failing runs still proved.** Mouse **moves** arrive and hit-test correctly in exactly the
runs where the press does nothing: `live.png` measures the row at **64.0** with the pointer away, and
`hover1.png`/`hover2.png` measure **90.0** and **87.0** on the same row, from the same run whose clicks
were ignored. So the widget is alive, laid out, hit-testable and receiving mouse input, and the press
is what is missing.

**What the working run measured at the press.** `w45_click_series.ps1` prints the foreground state
immediately before every `Down()`:

```
## after_force foreground_is_game=False foreground=0x30432 'RustDesk'
## wake_click cursor=349,846 foreground_is_game=True
## attempt=1 hover_lum=90,4 cursor=720,305 foreground_is_game=True fg=0x350724 'NightWithGrandpa  ' title_text_px_after=0
## CLOSED_ON_ATTEMPT_1
```

**RustDesk holds the foreground on this desktop.** A remote-desktop agent is a background process that
takes and re-takes activation, and a button press sent to a window that is not the foreground window is
spent on the activation itself. That single line explains the whole spread: the pointer still hovers
(the row highlights, because `WM_MOUSEMOVE` goes to whatever window is under the cursor, active or not),
while the press is consumed before Slate sees it. Nothing in `SButton`, `ExecuteOnClick` or
`ConfirmPlay` is implicated - and the earlier "the release is refused at `SButton.cpp:431`" reading was
the same phenomenon seen without the foreground datum (6.4.1).

**The instrument is now immune to it.** Every press in `w45_beta_probe.ps1` and
`w45_click_series.ps1` waits until `GetForegroundWindow()` **is** the game, re-asserting
`AttachThreadInput` + `SetForegroundWindow` + `BringWindowToTop` + `SetFocus` up to 30 times, and
prints the state it achieved (`## foreground_before_play_press=True`). With that in place the click
fired first time on every subsequent run.

⚠ **One instrument defect bit twice, and it is already in 6.6.** `w45_click_retry.ps1` logged from
inside a function that also returned a value (`return $hp`), so the diagnostic line was captured into
`$hp` instead of being printed - §6.6 item 4, "a function that logs with `Write-Output` returns an
array". The consequence: the two failing runs are missing the one field that would have named the cause
at the time. **A logging call inside a value-returning function is a silent data loss, not a style
choice.**

**What this does and does not change about the beta verdict.** It does not change it: the front end
leaves, the night runs, the pause round-trips - measured, three times, on the archived binary. What it
changes is the claim a future lane is allowed to make: a packaged run that shows the menu still up after
a click must report **the foreground state at the press**, or it has not measured the product.
