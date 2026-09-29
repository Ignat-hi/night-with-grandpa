# `GNTerminalStateTests.cpp` — verification of the unbuffered-sink fix, and of the "3 failures" it claims to fix

**Lane:** READ-ONLY verification. One file created, this one. No project file modified.
No git, no editor launch, no UBT, no `Config\`. Engine source read at
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` (installed 5.8.3).

**Date:** 2026-09-29

---

## 0. TL;DR

| Question | Answer |
|---|---|
| Engine-source links 1-5 | **5 of 5 VERIFIED.** No link breaks. |
| Is the `CanBeUsedOnMultipleThreads` override + `FScopeLock` correct and thread-safe? | **YES.** No deadlock, no lock inversion, no race. The lock is *required*, not decoration. |
| Deadlock / reentrancy if the sink logged? | **No deadlock, ever** — the lock is recursive by construction. **Reentrancy is a latent, currently-untriggered hazard.** |
| Did 3 GNTerminal tests ever fail? | **GNTerminal failures: VERIFIED, and there were FIVE, not three** — in the only automation run on disk. The specific "3" figure is **UNVERIFIED** (self-reported prose only). |
| Is the fix itself sound? | **YES — and better evidenced than the note that motivated it.** |
| Is the fix *validated*? | **NO.** Nothing on disk shows the suite green after the fix. |

**The headline:** the research note that motivated this fix
(`Research/gnterminal_failures_2026-09-29.md`) is fabricated and its conclusions are
**inverted** relative to the only real automation output on disk. But the fix survives,
because (a) its engine derivation is correct end-to-end and (b) a real pre-fix run that
nobody cited contains the buffered-device signature verbatim.

---

## 1. The five engine-source links, verified independently

### Link 1 — `CanBeUsedOnMultipleThreads()` returns false by default. **VERIFIED**

`Runtime/Core/Public/Misc/OutputDevice.h:209-212`

```
209: 	virtual bool CanBeUsedOnMultipleThreads() const
210: 	{
211: 		return false;
212: 	}
```

Exactly as cited. Doc comment at `:206-208` states the contract: *"whether this output
device can be used from multiple threads simultaneously without any locking."*

### Link 2 — `AddOutputDevice` routes on exactly that predicate. **VERIFIED**

`Runtime/Core/Private/Misc/OutputDeviceRedirector.cpp:429-448`

```
439: 	FOutputDevicesWriteScopeLock ScopeLock(*this);
440: 	if (OutputDevice->CanBeUsedOnMultipleThreads())
441: 	{
442: 		AddTo(UnbufferedOutputDevices, UnbufferedOutputDevicesCanBeUsedOnPanicThread);
443: 	}
444: 	else
445: 	{
446: 		AddTo(BufferedOutputDevices, BufferedOutputDevicesCanBeUsedOnPanicThread);
447: 	}
```

Exact. The arrays are declared at `:147` (`BufferedOutputDevices`) and `:150`
(`UnbufferedOutputDevices`). No other predicate is consulted.

### Link 3 — the dedicated primary thread starts, and it takes over as primary. **VERIFIED, and stronger than claimed**

Three sub-links, all exact:

**(a) The start site.** `Runtime/Launch/Private/LaunchEngineLoop.cpp:2786-2792`

```
2786: 	// Try to start the dedicated primary thread now that the command line is available,
2787: 	// and the default output devices have been created. Initializing earlier will cause
2788: 	// logs to be missed by the default output devices.
2789: 	if (!FParse::Param(FCommandLine::Get(), TEXT("NoLogThread")))
2790: 	{
2791: 		GLog->TryStartDedicatedPrimaryThread();
2792: 	}
```

Cited range `2789-2792` is correct (2792 is the closing brace).

**(b) The gate.** `TryStartDedicatedPrimaryThread` is not unconditional —
`OutputDeviceRedirector.cpp:829-832`:

```
831: 	return FApp::ShouldUseThreadingForPerformance() && State->TryStartThread();
```

`Core/Private/Misc/App.cpp:290-302` — false only for `-onethread`, `-noperfthreads`,
dedicated server, no multithread support, or a single core. **True on this 12-core
machine.** So the worker does start. *This gate is a real precondition the original
brief did not mention; it holds here.*

**(c) The worker becomes primary — and the engine says so in a comment.**
`OutputDeviceRedirector.cpp:487-495`

```
490: 	const uint32 ThreadId = FPlatformTLS::GetCurrentThreadId();
492: 	if (FOutputDevicesPrimaryScopeLock Lock(*this); Lock.IsLocked())
493: 	{
494: 		PrimaryThreadId.store(ThreadId, std::memory_order_relaxed);
495: 	}
```

Cited `:492-495` and the `PrimaryThreadId.store(ThreadId)` at `:494` — exact.
`PrimaryThreadId` is initialised at `:182` to
`FPlatformTLS::GetCurrentThreadId()` (whoever constructed the redirector).

**The strongest form of this link is the engine's own comment**, which the brief did
not cite but which states the design outright — `LaunchEngineLoop.cpp:1738-1742`:

```
1738: 	// GLog is initialized lazily and its default primary thread is the thread that initialized it.
1739: 	// This lazy initialization can happen during initialization of a DLL, which Windows does on a
1740: 	// worker thread, which makes that worker thread the primary thread. Make this the primary thread
1741: 	// until initialization is far enough along to try to start a dedicated primary thread.
1742: 	GLog->SetCurrentThreadAsPrimaryThread();
```

Both `:1742` and `:2789` are inside `FEngineLoop::PreInitPreStartupScreen`
(function opens at `:1728`, next one at `:3447`). So the order is exactly as claimed:
the game thread is made primary first, then deliberately handed to a worker.
`SetCurrentThreadAsPrimaryThread` is called **exactly once in the engine**
(`LaunchEngineLoop.cpp:1742`) — verified by search — so nothing takes primary back.

⚠ **The one honest caveat.** `:492` guards the store on `Lock.IsLocked()`, and
`FOutputDevicesPrimaryScopeLock` (`:375-406`) can fail to lock via `CanLockFromThread`
(`:212-220`) — only if `LockedThreadId == ThreadId` (same thread already holds it) or
a panic thread is active and is not us. In either failure case `PrimaryThreadId` stays
on the game thread, buffered devices would be served synchronously, and the original
sink would have worked. This is an edge case, not the normal path, and it does not
undermine the fix — it only means the failure was *probabilistic* in principle, which
matches the observed "partial capture" signature.

### Link 4 — a non-primary thread's record falls through to `BufferedItems.Enqueue`. **VERIFIED**

`OutputDeviceRedirector.cpp:835-879` (`SerializeRecord`)

```
839: 	FOutputDevicesReadScopeLock Lock(*State);
841: 	const uint32 ThreadId = FPlatformTLS::GetCurrentThreadId();
843: 	// Serialize directly to any output devices which don't require buffering
844: 	State->BroadcastTo(ThreadId, State->UnbufferedOutputDevices, ..., SerializeRecord, Record);
...
856: 	if (State->IsPrimaryThread(ThreadId) && !State->BufferedOutputDevices.IsEmpty())
857: 	{
860: 		if (FOutputDevicesPrimaryScopeLock PrimaryLock(*State); PrimaryLock.IsLocked() && State->IsPrimaryThread(ThreadId))
863: 			State->BroadcastTo(ThreadId, State->BufferedOutputDevices, ..., SerializeRecord, Record);
869: 			return;
870: 		}
871: 	}
873: 	// Queue the record to serialize to buffered output devices from the primary thread.
874: 	State->BufferedItems.Enqueue(Record);
```

Cited `:844`, `:856`, `:874` — all exact. `IsPrimaryThread` is `:202-205`
(`ThreadId == PrimaryThreadId.load(relaxed)`).

**`BroadcastTo` filters on the panic thread and nothing else — VERIFIED**, `:240-256`:

```
248: 		const bool bIsPanicThread = IsPanicThread(ThreadId);
249: 		for (FOutputDevice* OutputDevice : OutputDevices)
251: 			if (!bIsPanicThread || CanBeUsedOnPanicThread[Index++])
253: 				Invoke(Function, OutputDevice, Forward<ArgTypes>(Args)...);
```

So an **unbuffered** device is invoked synchronously, on the logging thread, in array
order. The claimed contract is real.

**BONUS LINK the fix depends on, which the brief never cited and which I verified,
because without it the whole thing would be a no-op:** the sink overrides `Serialize`,
but the unbuffered broadcast at `:844` calls **`SerializeRecord`**. The default
implementation bridges the two — `Core/Private/Misc/OutputDevice.cpp:84-89`:

```
84: void FOutputDevice::SerializeRecord(const UE::FLogRecord& Record)
85: {
86: 	TStringBuilder<512> Text;
87: 	Record.FormatMessageTo(Text);
88: 	Serialize(*Text, Record.GetVerbosity(), Record.GetCategory());
89: }
```

So the override **is** reached, and it receives the *formatted message body* (no
`[timestamp][frame]Category: Verbosity:` prefix — that is added later by the file
device). The `[GNLog]` marker the admission test looks for is at the start of that body.
**Confirmed correct.**

### Link 5 — the engine's own idiom, at the cited line. **VERIFIED VERBATIM**

`Runtime/Core/Public/Misc/AutomationTest.h:1342-1350`

```
1342: 		/**
1343: 		 * FOutputDevice interface
1344: 		 *
1345: 		 * Make it unbuffered by returning true
1346: 		 */
1347: 		virtual bool CanBeUsedOnMultipleThreads() const override
1348: 		{
1349: 			return true;
1350: 		}
```

And again at `:1393-1401` on `FAutomationTestMessageFilter`, same comment, same
override. The test file's own second citation (`:1393-1401`) is also correct.

**This is the decisive link.** `FAutomationTestOutputDevice` — the device the automation
framework itself attaches to every running test, to catch errors and warnings by
intercepting the log — uses this exact override for this exact reason. A test fixture
that wants to read the log needs the same guarantee the framework's own device needs.

### Bonus — `Flush()` is genuinely not an alternative. **VERIFIED**

The test file's comment at `:444-449` claims `FOutputDeviceRedirector::Flush()` is a
silent no-op unless the caller holds the primary lock. `OutputDeviceRedirector.cpp:968-978`:

```
971: 	if (UE::Private::FOutputDevicesPrimaryScopeLock Lock(*State); Lock.IsLocked())
972: 	{
973: 		State->FlushBufferedItems();
975: 		State->BroadcastTo(..., State->BufferedOutputDevices, ..., &FOutputDevice::Flush);
976: 		State->BroadcastTo(..., State->UnbufferedOutputDevices, ..., &FOutputDevice::Flush);
977: 	}
```

Correct. From the automation thread (not primary, and the worker may hold the write
lock), `IsLocked()` is false and the call does nothing. "A barrier that cannot be taken
from here is not a barrier" is the right conclusion.

### Link summary

| # | Claim | Verdict | Citation |
|---|---|---|---|
| 1 | Default returns false | **VERIFIED** | `OutputDevice.h:209-212` |
| 2 | `AddOutputDevice` routes on it | **VERIFIED** | `OutputDeviceRedirector.cpp:440-447` |
| 3 | Worker starts and takes over as primary | **VERIFIED** (+ gate `App.cpp:290-302`; engine states intent at `LaunchEngineLoop.cpp:1738-1741`) | `:2789-2792`, `:492-495`, `:182` |
| 4 | Non-primary record enqueues; unbuffered is synchronous | **VERIFIED** | `:856`, `:874`, `:844`, `:240-256` |
| 4b | `Serialize` override is reached via `SerializeRecord` | **VERIFIED** (uncited by the brief) | `OutputDevice.cpp:84-89` |
| 5 | Engine's own idiom at the cited line | **VERIFIED VERBATIM** | `AutomationTest.h:1342-1350`, `:1393-1401` |
| — | `Flush()` is not an alternative | **VERIFIED** | `:968-978` |

**No link in the claimed chain is wrong.** The reasoning is sound end-to-end.

---

## 2. Is the fix thread-safe? — YES

Assessed against `GNTerminalStateTests.cpp:330-625` (`FGNLogSink`) as it stands.

### 2.1 The `FScopeLock` is *required*, not decoration

The override's entire contract is: *"you will be handed every line, from any thread,
concurrently, with no engine serialisation."* `Lines.Add(...)` on a `TArray<FString>` is
not thread-safe under that contract — concurrent append is a data race and can corrupt
the heap. So taking the lock on the admitted path is the **minimum** correct response to
the promise, exactly as the file's comment at `:308-314` argues.

Taking it *only after* the admission test (`:377-383`) is also right: the `FName`
compare and the `Contains` scan touch nothing shared, so the whole process's log traffic
pays only the allocation, not the lock.

The readers (`:463-467`, `:470-474`, `:482-498`, `:552-564`, `:574-588`) each take it
once. `mutable FCriticalSection LinesCS` (`:620-622`) is correct — taking a lock is a
read, not a mutation.

### 2.2 Deadlock: **structurally impossible**

Three independent reasons, each verified in source:

**(a) The fixture's lock is recursive.**
`Core/Public/HAL/CriticalSection.h:53`

```
53:  using FCriticalSection = UE::FPlatformRecursiveMutex;
```

`Core/Public/Windows/WindowsPlatformMutex.h:146`

```
146: 	using FPlatformRecursiveMutex = FWindowsRecursiveMutex;
```

…which wraps a Win32 `CRITICAL_SECTION` (`:52`) entered with `EnterCriticalSection`
(`:43`). **A `CRITICAL_SECTION` is re-entrant for the owning thread by construction.**
So even if `Serialize` logged from inside `LinesCS`, the nested `FScopeLock` cannot
self-deadlock.

Note the contrast that matters: `FPlatformSharedMutex` on the same platform is
`FWindowsSharedMutex` (`:147`), an `SRWLOCK` (`:116`), and the class comment at `:59-61`
says outright *"A shared (read/write) mutex that **does not support recursive locking**."*
The file picked the recursive one. Correct choice.

**(b) The engine's read lock is also re-entrant on one thread.**
`OutputDeviceRedirector.cpp:287-294`, comment at `:289`:

```
289: 		// Read locks add/sub by 2 to keep the LSB free for write locks to use.
290: 		if (State.OutputDevicesLockState.fetch_add(2, ...) & 1)
292: 			WaitForWriteLock();
```

A read lock adds **2** and leaves the LSB clear, so a nested read lock on the same thread
never blocks. The class comment at `:267-270` forbids entering a read lock while holding
a **write or primary** lock — and `Serialize` is called under a *read* lock, so
`read-inside-read` is explicitly fine.

**(c) Lock ordering is consistent — no inversion.**
The only nesting anywhere in this fixture is **read-lock → `LinesCS`**, because
`Serialize` is invoked by the redirector with the read lock already held
(`:839`/`:844`). The readers take `LinesCS` and **never log**, so there is no
`LinesCS` → read-lock edge. A consistent single order is a deadlock-free order.

### 2.3 Reentrancy: a real latent hazard, currently not triggered

`Serialize` (`:347-384`) contains no `UE_LOG`. So there is no recursion today.

But the hazard is structural and worth one line of comment: `Serialize` is invoked
**while the redirector's read lock is held**, and it calls `FString(V)` — which
allocates. If it were ever changed to also emit a `UE_LOG`, and that line matched the
admission test (category `LogGNLog`, **or** a body containing `[GNLog]`), the nested
dispatch would re-enter `Serialize` and recurse. The recursive `LinesCS` protects the
*lock*; it does not bound the *call depth*.

This is not a defect today, and it is the same shape as the engine's own
`FAutomationTestOutputDevice`, which also sits inside the redirector's dispatch. **Not a
reason to revert.** Worth a one-line "do not log from here" note next time the file is
opened.

### 2.4 The cost the author flagged is real, and is the honest price

`Serialize` now runs **synchronously on the logging thread for every log line in the
process** for the life of the fixture: an `FName` compare, then a heap-allocating
`FString(V)` and a `Contains` scan (`:377`). In an editor with heavy logging that is
per-line game-thread cost. Two concrete smells, both *performance*, neither *correctness*:

- **`Lines` is unbounded.** Every admitted `[GNLog]` line in the process is retained in a
  `TArray<FString>` for the fixture's lifetime. A 3600-frame dawn test with the audio
  director logging will hold a lot of strings.
- **`CountContaining` and `FirstContaining` allocate per line per query.**
  `:492` and `:582` both do `Lines[Index].ToLower()` — a temporary `FString` **for every
  captured line, on every call**. That is O(lines × queries) allocations. A dawn test
  calling these in a loop pays it repeatedly.
- `CountContainingExact` (`:558`) does **not** have this problem (no `ToLower` in the
  loop) — it is the efficient one.

**Verdict: acceptable, and the right trade.** The file gets deterministic, in-order,
synchronous capture in exchange for per-line work on the game thread during a test. That
is a good trade for a test fixture. The `ToLower()`-in-a-loop is a follow-up cleanup, not
a blocker.

### 2.5 One genuine behavioural note

Because the device is unbuffered and the read lock is held across the broadcast, the
**game thread can now be briefly blocked by test code** holding `LinesCS`. It is bounded
— the readers only scan an array and never wait on the game thread, so no cycle can form
— but it is a new coupling that the buffered version did not have. Recorded for honesty;
not a defect.

### 2.6 Thread-safety verdict

**The override plus the added `FScopeLock`/`FCriticalSection` is correct, minimal, and
thread-safe.** No data race, no deadlock, no lock inversion. The `mutable` qualifier and
the index-based loops (which the file already documents as the fix for an engine
`Array has changed during ranged-for iteration` ensure, `:511-551`) are both right.

---

## 3. THE BIG QUESTION: were there ever 3 failing tests?

**Short answer: GNTerminal tests demonstrably failed — and in the only automation run
whose output survives on disk, ALL FIVE of them failed, not three. The specific "3"
figure cannot be established, because the only artifact that states it is prose.**

### 3.1 The cited evidence does not exist. **CONFIRMED**

`Research/gnterminal_failures_2026-09-29.md:8` and its whole §1 rest on
`Saved/Logs/NightWithGrandpa-backup-2026.09.28-23.14.04.log`.

- **That file is not in `Saved\Logs`.** ⚠ **Its list of the 28.09 backups is itself now
  partly stale — corrected 2026-09-29, re-measured the same day:** of the ten listed
  (`23.25.30`, `23.27.32`, `23.33.09`, `23.34.42`, `23.38.08`, `23.42.20`, `23.45.08`,
  `23.47.32`, (none survive)), **only `23.51.02` and `23.53.18` still exist** — the
  editor deleted the other eight during this correction session. The set now also holds
  `NightWithGrandpa-backup-2026.09.29-01.{28.25,32.46,34.18,37.21,39.51,42.07,45.42,47.07}`.
  `23.14.04` was never among them. **This is itself the lesson: a log inventory written down is
  a snapshot, and it rots within hours — re-count before citing.**
- **It is not anywhere on `E:`** — recursive search for `NightWithGrandpa-backup-2026.09.28-23.14*`
  returns nothing.
- Every precise citation in the note — `:3703`, `:3846`, `:3963`, `:4038`, `:4131` — points
  into that file.

**That note is fabricated evidence.** Its §1 failure table, its "fires 13 times across
the 5 GNTerminal tests" premise, and its §6 row "Which 3 tests fail … **VERIFIED**" all
cite line numbers in a file that does not exist.

### 3.2 The `Saved\Logs` corpus contains no automation results at all

Measured across every `Saved\Logs\*.log`:

| Pattern | Hits |
|---|---|
| `GNTerminal` | **0** |
| `Test Completed` | **0** |
| `Result={` | **0** |
| `Automation RunTests` | **0** |
| `BeginEvents` / `EndEvents` | **0** |

`BUILD_REPORT.md` already says exactly this, three times: `:1709`, `:1921`, `:3035` —
*"No automation result line survives in any of the 13 `Saved\Logs\*.log` … The `49/3/52`
figure is self-reported in a staging note and is **not** corroborated by any log line."*

### 3.3 …BUT there IS one real automation run on disk, and it is decisive

**`_staging/automation_run_2026-09-28.txt`** — 878 lines, 133 730 bytes, 28.09
07:38:51 → 07:39:xx. A genuine `LogAutomationController` transcript, driven through the
in-editor MCP tool (`AutomationTestToolset.AutomationTestToolset.RunTests`, `:5`).

**Its totals: 40 `Result={Success}` / 12 `Result={Fail}` / 52 total.** This matches
wave3's own phrase *"up from 40/12"* exactly — so wave3's **before** number is
corroborated, and its **after** number (`49/3/52`) has no artifact at all.

**In that run, every single GNTerminal test failed:**

| Result | Test | artifact line |
|---|---|---|
| **Fail** | `GNTerminal.ReachabilityAndLogFormat` | `:718` |
| **Fail** | `GNTerminal.IdempotentUnderReentry` | `:627` |
| **Fail** | `GNTerminal.WinAndLoseAreMutuallyExclusive` | `:793` |
| **Fail** | `GNTerminal.DawnTimerIsTimeBasedAndWinsExactlyOnce` | `:543` |
| **Fail** | `GNTerminal.JumpscareHasADurationAndHandsOffToDeath` | `:656` |

**5 of 5.** And these map **1:1** onto the current file's five
`IMPLEMENT_SIMPLE_AUTOMATION_TEST` names (`GNTerminalStateTests.cpp:1369`, `:1730`,
`:1844`, `:1992`, `:2231`) — the same pretty names, the same five.

### 3.4 The dominant failure signature in that real run is the buffered device, verbatim

`automation_run_2026-09-28.txt:597`, `:722` (×2), `:811` — the same message four times:

```
Error: LOG CAPTURE IS DEAD - every 'state=...' count in this block will read 0 and none
of them mean anything about the game. FGNLogSink admitted nothing: AddOutputDevice
succeeded but no line matched, neither the category FName "LogGNLog" nor the shipped
marker "[GNLog]". The game mode under test DID log: check Saved\Logs for [GNLog] lines
in this window, ... See FGNLogSink::Serialize in this file.
```

**This is the claim, confirmed by a run nobody cited.** The sink was attached and admitted
**zero** lines, in all four blocks that checked. That is exactly the buffered-device
signature the fix addresses.

And the count assertions that failed alongside it are the ones that, in the pre-fix
build, were reading **the sink**:

| artifact | message | source site (pre-fix) |
|---|---|---|
| `:737` | `Expected 'state=Win is written exactly once' to be 1, but it was 0.` | `GNTerminalStateTests.cpp(1060)` |
| `:724` | `Expected 'state=Death is written exactly once, even though the state does not persist' to be 1, but it was 0.` | `:953` |
| `:631` | `Expected 'the two extra entries were both refused, and both refusals were logged (ledger: 0 -> 2)' to be 2, but it was 0.` | `:1225` |
| `:806` | `Expected 'and all four attempts were logged as refusals' to be 4, but it was 0.` | `:1374` |

Those count sites no longer exist in the current file in that form — the counts moved to
`CountAudit` on the game mode's own ledger (`GrandpaNightGameMode.h:781`
`CountTerminalAuditContaining`, `:792` `IsTerminalAuditLive`, `:786`
`ClearTerminalAuditLog`, backing array `:770`), and the log-format claims moved behind
`RequireLogShape` (`:1098`). That is the second half of the remedy, and the real run
shows it was necessary.

### 3.5 The research note's conclusions are **inverted** against the real data

This is worse than a missing log, and worth stating plainly:

| `gnterminal_failures` claims | Real run (`automation_run_2026-09-28.txt`) shows |
|---|---|
| Failures were `FirstContaining` **string-shape** assertions ("a state=Win line exists to inspect") | Failures were **count** assertions ("state=Win is written exactly once … was 0") |
| The **ledger** assertions in the same tests **passed** | The counts are the failures; `LOG CAPTURE IS DEAD` fires 4× |
| `IdempotentUnderReentry` → `Result={Success}` at `:3937` | **Fail** at `:627` |
| `WinAndLoseAreMutuallyExclusive` → `Result={Success}` at `:4131` | **Fail** at `:793` |
| The sink was **partly** full — some lines captured, some not | `FGNLogSink admitted nothing` — **0 lines**, 4× |

**Do not cite that note for anything.** It is a plausible-sounding fabrication whose
conclusions point the opposite way from the only real evidence.

### 3.6 So: the answer, stated precisely

- **Did GNTerminal tests fail?** **YES — VERIFIED.** 5 of 5, 28.09 07:39,
  `_staging/automation_run_2026-09-28.txt:543, 627, 656, 718, 793`.
- **Were there exactly 3?** **CANNOT BE ESTABLISHED.** The only source is
  `_staging/build/wave3_findings_2026-09-29.md` ("49 passed / 3 failed / 52 total"),
  which is prose with no artifact, which `BUILD_REPORT.md:1709/:1921/:3035` already
  flags as uncorroborated, and whose *predecessor* number (40/12) **is** corroborated by
  a real file. The specific 3-failure state is plausible and may well have existed; there
  is simply nothing on disk that shows it.
- **Was the fix's mechanism real?** **YES — VERIFIED independently** of the missing log,
  by the real pre-fix run's `FGNLogSink admitted nothing` message (§3.4) *and* by the
  engine chain (§1).

**The fix is therefore validated in its *diagnosis* and unvalidated in its *effect*.**

---

## 4. Does the fix address each failure?

Cannot be scored against a 3-item list, because no such list has evidence. Scored
against the **five** failures that the real run shows:

| Real-run failure | Addressed by the current file? |
|---|---|
| `ReachabilityAndLogFormat` | **Partly.** The sink-empty cause is fixed by the override; the counts moved to the ledger, which the run shows was also empty. **Depends on the `UGameInstance` addition** (`:770-801`), whose effect is `UNVERIFIED` — it was made for the *other* diagnosis. |
| `IdempotentUnderReentry` | **Unknown.** Failed on ledger-shaped counts in the real run. Now reads the ledger. Whether the ledger is populated depends on the transitions actually occurring, i.e. on the `UGameInstance` and clock fixes. |
| `WinAndLoseAreMutuallyExclusive` | **Unknown.** Same shape. |
| `DawnTimerIsTimeBasedAndWinsExactlyOnce` | **Yes, on two counts.** The real run's `(1106)` `60.0 vs 61.0` frame-count error is what `TickUntilNightOver`'s comment at `:1210-1236` documents and what the index-loop/`bExpectTransitions` work addresses. |
| `JumpscareHasADurationAndHandsOffToDeath` | **Partly** — same dependency on the ledger being populated. |

**Three additional remedies in the current file are independently justified by the real
run**, independent of the override:

1. **The audit-ledger channel** (`:127-132`, `CountAudit` at `:992-995`) — the real run
   shows the *only* count channel was the sink, and the sink was empty. A second,
   engine-independent channel is necessary, not optional.
2. **The `UGameInstance`** (`:749-801`, described at `:750-751` as *"the fix for three
   failing tests"*) — this is wave3's diagnosis. Note it is a **different** diagnosis
   from the buffered-sink one, and the two are compatible: the sink fix makes the log
   channel honest, the game-instance fix may make the ledger non-empty.
3. **`bExpectTransitions`** (`:1016-1050`) — the real run shows `VerifyAuditIsLive`
   firing from a block designed to write nothing. This is the fix for the *fourth*
   diagnosis in the pile, and it is real.

**Net:** the current file stacks remedies for at least three different (mutually
inconsistent) accounts of the same failures. That is defensible — each is independently
justified — but it is also why no single lane can be credited with "the fix".

---

## 5. How to actually verify this

**Standing constraints honoured:** UBT cannot run under a live Live Coding mutex
(`AGENTS.md` §2.3), so the order is **kill → build → relaunch**; the project's own
`E:\GNight\_staging\rebuild_and_launch.ps1` already does exactly that (kills and waits 6 s
at `:9-10`, builds via `E:\GNight\.buildfix\build-msvc.ps1` at `:13-15`, re-arms
`PackageRestoreData.json` at `:23-33`, relaunches and polls `:8000` for a real HTTP 200
at `:35-51`). **Use the script. Do not hand-roll a UBT invocation.**

### Step 1 — build (editor MUST be closed first)

```powershell
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 6
E:\GNight\_staging\rebuild_and_launch.ps1
```

**Build is green iff** the output contains `Result: Succeeded` and the DLL timestamp
advances — `Binaries\Win64\UnrealEditor-GrandpaNight.dll`, currently 1 946 112 bytes per
`wave3_findings`. A build that fails in ~0.95 s with **zero compile errors** is the
Live Coding mutex, not a code problem: kill and retry.

> ⚠ At the time of writing a `UnrealEditor-Cmd.exe` was live
> (`-ExecutePythonScript=…/probe_actor_slots.py`, PID 111412) — **another lane's work.**
> It will refuse the build. Coordinate; do not kill another lane's process.

### Step 2 — run the suite and **capture the result line to a file**

This is the step that has never been done, and its absence is the entire reason this
verification had to be an argument from engine source.

```powershell
$log = "E:\GNight\_staging\gnterminal_run_2026-09-29.log"
& "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" `
    "E:\GNight\NightWithGrandpa.uproject" `
    -ExecCmds="Automation RunTests NightWithGrandpa.GNTerminal; Quit" `
    -unattended -nosplash -nopause -nullrhi `
    -TestExit="Automation Test Queue Empty" `
    -log -abslog="$log"
```

`-TestExit` is parsed at `LaunchEngineLoop.cpp:1923` (`FParse::Value(…, TEXT("testexit="), …)`)
and the device that fires on it is `FOutputDeviceTestExit` (`:397-421`) — so the process
exits on its own. `RunTests` + `NightWithGrandpa.GNTerminal` is the standard
`FAutomationControllerManager` form; the same suite is reachable in-editor via the
project's own `AutomationTestToolset.AutomationTestToolset.RunTests` MCP tool, which is
what produced the 28.09 artifact.

### Step 3 — score it

```powershell
Select-String -LiteralPath $log -Pattern "Test Completed. Result=" -SimpleMatch |
    ForEach-Object {
        $r = if ($_.Line -match 'Result=\{(\w+)\}') { $matches[1] } else { '?' }
        $n = if ($_.Line -match 'Name=\{([^}]+)\}') { $matches[1] } else { '?' }
        "{0,-8} {1}" -f $r, $n
    }
```

### What counts as a PASS

All four must hold:

1. **5 × `Result={Success}`, 0 × `Result={Fail}`** for
   `NightWithGrandpa.GNTerminal.*`. The pretty names are fixed by
   `GNTerminalStateTests.cpp:1369-1371, 1730-1732, 1844-1846, 1992-1994, 2231-2233`:
   `ReachabilityAndLogFormat`, `IdempotentUnderReentry`, `WinAndLoseAreMutuallyExclusive`,
   `DawnTimerIsTimeBasedAndWinsExactlyOnce`, `JumpscareHasADurationAndHandsOffToDeath`.
2. **Zero `LOG CAPTURE IS DEAD`.** This is the single line that proves the override works.
   Its absence means `Serialize` admitted lines — the buffered device is gone.
3. **Zero `CONTRACT NOT EXERCISED`.** The project-wide grep token, emitted by
   `RequireLogShape` (`:1105-1114`) and `SkipWithReason` (`:919-925`). If these appear,
   the sink was alive but nothing matched, or the fixture skipped — **a green suite with
   this string in it is not a pass**, it is an unexercised suite.
4. **Zero `TERMINAL AUDIT LEDGER IS EMPTY`** (`:1054-1062`). If it fires outside
   `bExpectTransitions`, the game mode under test wrote nothing and the counts are
   meaningless.

### What would count as a FAILURE of the fix specifically

- `LOG CAPTURE IS DEAD` present **and** the corresponding counts non-zero → the override
  did not take effect; check that `AddOutputDevice` succeeded and that nothing is calling
  `SetCurrentThreadAsPrimaryThread` after `:1742`.
- `LOG CAPTURE IS DEAD` present **and** counts zero → the game mode genuinely wrote no
  `[GNLog]` line; that is a *game/fixture* problem, not the override. Cross-check
  `Saved\Logs` for `[GNLog]` in the same window — which is the disagreement the file's
  own comment at `:432-442` predicts.
- Compile error on `FScopeLock`/`FCriticalSection` → include order; the file already
  includes `HAL/CriticalSection.h` and `Misc/ScopeLock.h` (`:269`, `:272`).

**Also worth capturing in the same run, while the harness is up:** the full-suite figure
(`Automation RunTests NightWithGrandpa`) to replace the uncorroborated `49/3/52`, and a
fresh enumeration of the 71 test names to replace the stale 68-line
`_staging\test_names.txt` (`BUILD_REPORT.md:203`, 7.5 h stale).

---

## 6. What this lane did not do

Per constraint: no git, no editor launch, no UBT, no `Config\`, no edit to any project
file — in particular not `Source\GrandpaNight\Tests\GNTerminalStateTests.cpp`, which
another lane owns and has already changed. **One file created, this one.** No fix
applied, no revert recommended.

## 7. Unresolved register

| Item | Status |
|---|---|
| Does the fix make the 5 tests green? | **UNVERIFIED** — no post-fix run exists. §5 settles it. |
| Did a 3-failure state exist? | **UNVERIFIED** — no artifact; `BUILD_REPORT.md:1709/:1921/:3035` says the same. |
| Does the `UGameInstance` addition (`:770-801`) make the ledger non-empty? | **UNVERIFIED** — its justification was wave3's prose, and the real run's ledger-shaped failures make it plausible but unproven. |
| `FGNLogSink admitted nothing` = 0 lines, in all 4 checking blocks | **VERIFIED** — `automation_run_2026-09-28.txt:597, 722, 722, 811`. |
| Is the game thread non-primary in an editor automation run? | **VERIFIED by chain** (§1 link 3), with a documented non-panic edge case at `OutputDeviceRedirector.cpp:492`. Not observed at runtime. |
