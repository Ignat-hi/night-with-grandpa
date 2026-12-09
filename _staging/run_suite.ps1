# Run the project's automation suite and report it HONESTLY.
#
# WHY THIS FILE EXISTS
# --------------------
# The test count in this project has been wrong four separate times, and every time
# for the same reason: the command did not select the tests that exist. AGENTS.md
# 3 trap 5 records the canonical failure -- `Automation RunTests NightWithGrandpa`
# cannot select the 16 tests rooted at `GrandpaNight.*`. They did not fail, did not
# warn, and appeared in no count, and the suite reported green.
#
#   * A GREEN AUTOMATION RUN IS A STATEMENT ABOUT THE TESTS THAT WERE FOUND,
#     NEVER ABOUT THE TESTS THAT EXIST.
#
# And there is a SECOND, newer way to be wrong, which this version exists to stop.
# A run can be ABANDONED part-way -- the process self-exits, or dies, and the log
# just stops mid-test. Every test that had already finished still carries its
# verdict line. So the log contains a number, a confident one, and the script that
# reads it cannot tell it apart from a finished run.
#
#   * A COUNT IS A CLAIM ABOUT A RUN THAT FINISHED. PROVE THE RUN FINISHED.
#
# Measured 2026-10-05 by sweeping every automation log on disk. 155 logs carry a
# `Found N automation tests` banner. Four of them have N > completed:
#
#   | log                            | found | completed | missing | how it died            |
#   |--------------------------------|-------|-----------|---------|------------------------|
#   | testrun_clothrender_rhi.log    |   213 |       117 |      96 | self-exited mid-test   |
#   | testrun_remediation.log        |    85 |        12 |      73 | crashed (StaticShutdownAfterError) |
#   | testrun_after_guard.log        |    16 |        12 |       4 | crashed                |
#   | regression_out.log             |   161 |         6 |     155 | crashed                |
#
# Each of those four would have had a number printed from it. The old script
# printed `Test Completed : 117` for the first one and then, because zero tests had
# `Result={Fail}`, it printed PASS.
#
# THE THREE STATES, AND WHY THE MARKER IS NOT THE ANSWER
# -----------------------------------------------------
# The obvious instrument is the engine's own `**** TEST COMPLETE. EXIT CODE: N ****`.
# It is not sufficient, and _staging/testrun_after_guard.log is why:
#
#   found=16 completed=12 missing=4
#   ... Executing StaticShutdownAfterError
#   ... FPlatformMisc::RequestExitWithStatus(1, 3, LaunchWindowsStartup.ExceptionHandler)
#   LogExit: Display: **** TestExit: Automation Test Queue Empty ****
#
# The CRASH flushed the queue and printed the marker. A marker can be manufactured
# by the failure it is supposed to detect. So:
#
#   * ARITHMETIC (found vs. verdict count) IS AUTHORITATIVE. It is the only signal
#     that cannot be produced by a shutdown.
#   * THE MARKER IS CORROBORATION ONLY, and is printed, never decisive.
#
# Across all 155 logs the two agree on 154. The single disagreement is the crash
# above, and there the arithmetic is the one that is right.
#
# EXIT CODES -- read these, do not infer from the prose
# ---------------------------------------------------
#   0  PASS        COMPLETE, and every test Success.
#   1  TESTS FAILED COMPLETE, and at least one Fail. A real, finished, red run.
#   2  INFRA       The script could not measure. No exe, no log, log stayed locked,
#                  or the log has no automation banner at all. Never a test verdict.
#   3  EMPTY       The filter matched ZERO tests. A silent skip, not a pass.
#   4  INCOMPLETE  The run did not finish: found=N completed=M missing=K>0.
#   5  CRASHED     Fatal-error markers are present. Never reported as PASS.
#
# 3 and 4 are the two codes that used to be 0 and 1 respectively, i.e. used to be
# indistinguishable from a green run.
#
# USAGE
#   pwsh -File E:\GNight\_staging\run_suite.ps1 -Tag peek            # -nullrhi
#   pwsh -File E:\GNight\_staging\run_suite.ps1 -Tag peek -Rhi       # with RHI up
#   pwsh -File E:\GNight\_staging\run_suite.ps1 -AnalyzeLog <path>    # verdict only,
#                                                                    # does NOT run
#                                                                    # the engine
param(
  [Parameter(Mandatory = $true)][string] $Tag,
  [switch] $Rhi,
  [int]    $TimeoutSeconds = 3600,
  # Re-run the detector over a log already on disk and print its verdict. Does not
  # launch the engine. This is how the detector is proven against real evidence.
  [string] $AnalyzeLog
)

$ErrorActionPreference = 'Continue'

# ⛔ THE THREE STATES. Named here so there is one spelling of each in this file.
$script:EXIT_PASS       = 0
$script:EXIT_TESTFAIL   = 1
$script:EXIT_INFRA      = 2
$script:EXIT_EMPTY      = 3
$script:EXIT_INCOMPLETE = 4
$script:EXIT_CRASH      = 5

# The filter the project's tests actually live under. BOTH roots, and the `+` is
# load-bearing: `GrandpaNight` alone cannot select the NightWithGrandpa.* tests.
$script:EXPECTED_FILTER = 'GrandpaNight+NightWithGrandpa'

# ---------------------------------------------------------------------------------
# Read-AutomationVerdict
#
# The detector. One implementation, used by both the run path and -AnalyzeLog, so
# a verdict printed today and a verdict printed about a log from last week are
# produced by the same code and are comparable.
#
# Counting rules, all three of which exist because the wrong instrument reported a
# confident zero:
#   * [System.IO.File]::ReadAllLines, NEVER Measure-Object -Line -- it skips blank
#     lines and under-counts.
#   * COUNT LINES with (@(...)).Count, NEVER .Matches.Count -- Select-String
#     -AllMatches returns an empty .Matches on a string that IS present, so a sweep
#     built on it reports "0 hits" for real evidence.
#   * NEVER swallow a read failure into an empty array. An exception that becomes
#     $null becomes a zero, and a zero that came from an exception looks exactly
#     like a clean run.
# ---------------------------------------------------------------------------------
function Read-AutomationVerdict {
  param([Parameter(Mandatory = $true)][string] $Path)

  if (-not (Test-Path -LiteralPath $Path)) {
    throw "no such log: $Path"
  }

  $L = $null
  try {
    $L = [System.IO.File]::ReadAllLines($Path)
  } catch {
    # Re-throw rather than fall through. A zero built on a failed read is not a
    # result, it is a lie with a number attached.
    throw "could not read $Path : $($_.Exception.Message)"
  }
  if ($null -eq $L) { throw "read returned null for $Path" }

  # --- found: the banner the engine prints after resolving the filter -------------
  $banner = @($L | Where-Object { $_ -match 'Found\s+(\d+)\s+automation tests based on' })
  $foundN = 0
  $filter = ''
  if ($banner.Count -gt 0) {
    $m = [regex]::Match($banner[0], 'Found\s+(\d+)\s+automation tests based on')
    $foundN = [int]$m.Groups[1].Value
    $fm = [regex]::Match($banner[0], "based on '([^']*)'")
    if ($fm.Success) { $filter = $fm.Groups[1].Value }
  }

  # --- the roster the engine enumerates under the banner ---------------------------
  # Without it we can still SAY a run is incomplete; we just cannot NAME the missing
  # tests. Reported honestly rather than faked.
  $roster = New-Object System.Collections.Generic.List[string]
  $rosterOk = $false
  $start = -1
  if ($banner.Count -gt 0) {
    $stop = $L.Count
    for ($i = 0; $i -lt $L.Count; $i++) {
      if ($L[$i] -match 'Found\s+\d+\s+automation tests') { $start = $i; break }
    }
    if ($start -ge 0) {
      for ($i = $start + 1; $i -lt $L.Count; $i++) {
        if ($L[$i] -match 'Test Started') { $stop = $i; break }
      }
      for ($i = $start + 1; $i -lt $stop; $i++) {
        if ($L[$i] -match 'LogAutomationCommandLine: Display:\s+(\S+)$') { $roster.Add($Matches[1]) }
      }
      $rosterOk = ($roster.Count -gt 0)
    }
  }

  # --- verdicts ---------------------------------------------------------------------
  $completed = @($L | Where-Object { $_ -match 'LogAutomationController: (Display|Error): Test Completed\.' })
  $success   = @($completed | Where-Object { $_ -match 'Result=\{Success\}' })
  $failed    = @($completed | Where-Object { $_ -match 'Result=\{(Fail|Failed)' })
  $none      = @($completed | Where-Object { $_ -match 'Result=\{None' })
  # A real verdict is Success or Fail. `Result={None}` is the engine saying "I ran it
  # and have nothing to report", which is precisely a MISSING verdict, not a pass.
  #
  # Count UNIQUE PATHS, not lines. A retried or duplicated 'Test Completed' line
  # would otherwise inflate the verdict count past `found`, and a `Max(0, ...)` clamp
  # would then quietly hide the very incompleteness this file exists to catch.
  # Unique-path counting makes a duplicate harmless instead of load-bearing.
  $verdictPaths = @($completed | Where-Object { $_ -match 'Result=\{Success\}|Result=\{(Fail|Failed)' } |
    ForEach-Object { [regex]::Match($_, 'Path=\{([^}]*)\}').Groups[1].Value } |
    Where-Object { $_ -ne '' } | Sort-Object -Unique)
  $verdictN  = $verdictPaths.Count
  $render    = @($completed | Where-Object { $_ -match 'Render' })

  # If the engine reports MORE distinct verdicts than it announced finding, the two
  # counts disagree and we do not get to pick the flattering one.
  $contradiction = ($verdictN -gt $foundN)

  $missing = [Math]::Max(0, $foundN - $verdictN)
  $missingNames = @()
  if ($rosterOk) { $missingNames = @($roster | Where-Object { $verdictPaths -notcontains $_ }) }
  $rosterMismatch = ($rosterOk -and ($roster.Count -ne $foundN))

  # --- corroboration only. Never decisive. See the header. --------------------------
  $testComplete = @($L | Where-Object { $_ -match '\*\*\*\* TEST COMPLETE' }).Count
  $queueEmpty   = @($L | Where-Object { $_ -match 'Automation Test Queue Empty' }).Count
  $crashLines   = @($L | Where-Object {
    $_ -match 'Fatal error|Unhandled Exception|=== Critical error|Assertion failed|StaticShutdownAfterError'
  })

  # Was this file even LAUNCHED as a suite run? The command line is the only
  # trustworthy witness, and the obvious alternative is a trap.
  #
  # The trap: `LogAutomationTest: Error: Condition failed` appears 17 times in EVERY
  # editor boot on this machine -- in PIE logs, in census logs, in capture logs. It
  # is a boot artefact. Counting it as "automation activity" makes a build log look
  # like an empty suite run, which is a false accusation against a filter that was
  # never passed. Measured: 17 such lines in pie_L_ParkNight_104439.log, shots.log,
  # census.log and testrun_2026-09-29_menu_fix.log alike.
  #
  # So: `Automation RunTests` in the engine's own command line, nothing else.
  # Measured across _staging: 156 logs were launched as suite runs, 155 printed a
  # Found banner, and 2 said RunTests with no banner at all --
  # testrun_2026-09-29_menu_fix.log and testrun_b22_nullrhi.log. Those two are the
  # only measured instances of a REAL empty run.
  $suiteRequested = @($L | Where-Object {
    $_ -match 'LogInit: Command Line:' -and $_ -match 'Automation RunTests'
  }).Count -gt 0

  # The command line AS THE ENGINE RECEIVED IT. This is the anti-truncation receipt.
  $cmdSeen = ''
  $cmdLine = @($L | Where-Object { $_ -match 'LogInit: Command Line:' } | Select-Object -First 1)
  if ($cmdLine.Count) {
    $c = $cmdLine[0] -replace '^.*Command Line:\s*', ''
    $cmdSeen = $c
  }

  $elapsed = 0.0
  $firstStamp = ''
  $lastStamp  = ''
  foreach ($ln in $L) {
    # First bracketed token of the line. ⛔ NOT a hand-built date pattern: the log
    # stamp is `2026.10.04-19.53.01:226`, which carries ONE colon, so a pattern
    # written `:\d+:\d+` demands two and silently yields an empty string. That empty
    # string would print as `[ .. ]` and read as "no timing information" when in
    # fact the information was there all along.
    $sm = [regex]::Match($ln, '^\[([^\]]+)\]')
    if ($sm.Success) {
      if (-not $firstStamp) { $firstStamp = $sm.Groups[1].Value }
      $lastStamp = $sm.Groups[1].Value
    }
  }

  # --- the verdict, decided on arithmetic alone ------------------------------------
  $state = 'COMPLETE'
  $code  = $script:EXIT_PASS
  if ($contradiction) {
    # More distinct verdicts than tests found. The log contradicts itself and we are
    # not entitled to resolve it in our favour.
    $state = 'CONTRADICTORY'
    $code  = $script:EXIT_INFRA
  } elseif ($foundN -eq 0) {
    if ($suiteRequested) {
      # The engine was told to run tests and never resolved one. The filter is the
      # suspect, and this is the truncation/one-root signature.
      $state = 'EMPTY'
      $code  = $script:EXIT_EMPTY
    } else {
      # This file was never launched as a suite run. We cannot measure it, and we
      # must not accuse its filter of matching nothing.
      $state = 'NOT-A-SUITE-LOG'
      $code  = $script:EXIT_INFRA
    }
  } elseif ($missing -gt 0) {
    $state = 'INCOMPLETE'
    $code  = $script:EXIT_INCOMPLETE
  } elseif ($crashLines.Count -gt 0) {
    $state = 'CRASHED'
    $code  = $script:EXIT_CRASH
  } elseif ($failed.Count -gt 0) {
    $state = 'COMPLETE-FAILED'
    $code  = $script:EXIT_TESTFAIL
  }

  return [pscustomobject]@{
    Path          = $Path
    LineCount     = $L.Count
    Found         = $foundN
    Verdict       = $verdictN
    Completed     = $completed.Count
    Success       = $success.Count
    Failed        = $failed.Count
    None          = $none.Count
    Render        = $render.Count
    SuiteRequested = $suiteRequested
    Missing       = $missing
    MissingNames  = $missingNames
    RosterOk      = $rosterOk
    RosterCount   = $roster.Count
    RosterMismatch = $rosterMismatch
    Contradiction  = $contradiction
    Filter        = $filter
    CmdSeen       = $cmdSeen
    TestComplete  = $testComplete
    QueueEmpty    = $queueEmpty
    CrashLines    = $crashLines
    FirstStamp    = $firstStamp
    LastStamp     = $lastStamp
    State         = $state
    ExitCode      = $code
  }
}

# ---------------------------------------------------------------------------------
# Write-Verdict
# ---------------------------------------------------------------------------------
function Write-Verdict {
  param([Parameter(Mandatory = $true)] $V, [string] $Label = '')

  Write-Output ""
  Write-Output ("=== VERDICT{0} ===" -f $Label)
  Write-Output ("  file          : {0}" -f (Split-Path -Leaf $V.Path))
  Write-Output ("  lines         : {0}   [{1} .. {2}]" -f $V.LineCount, $V.FirstStamp, $V.LastStamp)

  # --- the filter as the ENGINE RECEIVED IT ---------------------------------------
  # Look for `GrandpaNight+N` with nothing after it. That is not a typo, it is what
  # arrives when the -ExecCmds value is passed unquoted and PowerShell splits it on
  # spaces: it matches no test, prints nothing, and sits there looking like a slow
  # machine. One glance at the two lines below settles it.
  Write-Output "  --- filter, as the engine received it ---"
  if ($V.CmdSeen) {
    $short = if ($V.CmdSeen.Length -gt 190) { $V.CmdSeen.Substring(0,190) + ' ...' } else { $V.CmdSeen }
    Write-Output ("    engine saw  : {0}" -f $short)
  } else {
    Write-Output "    engine saw  : (no 'LogInit: Command Line:' line in this log)"
  }
  if ($V.Filter) {
    $trunc = ($V.Filter -match '^GrandpaNight\+N($|[^+]*)') -and ($V.Filter -ne $script:EXPECTED_FILTER)
    Write-Output ("    engine used : '{0}'{1}" -f $V.Filter, $(if ($trunc) { '   <-- TRUNCATED' } else { '' }))
    if ($V.Filter -ne $script:EXPECTED_FILTER) {
      Write-Output ("    expected    : '{0}'   MISMATCH" -f $script:EXPECTED_FILTER)
    }
  } else {
    Write-Output ("    engine used : (no banner, so no filter was resolved)")
  }
  if ($V.State -eq 'NOT-A-SUITE-LOG') {
    Write-Output ""
    Write-Output ("  UNMEASURABLE[{0}] This file was never launched as a suite run." -f $script:EXIT_INFRA)
    Write-Output ("    {0} lines, and no 'Found N automation tests' banner." -f $V.LineCount)
    Write-Output "    Its command line does not contain 'Automation RunTests', so no filter"
    Write-Output "    was ever resolved and no suite verdict exists. It is a build log, a PIE"
    Write-Output "    log or a capture log. No count is printed, because none is derivable."
  }

  Write-Output "  --- arithmetic (authoritative) ---"
  Write-Output ("    found       : {0}" -f $V.Found)
  Write-Output ("    verdict     : {0}   (Success {1} + Fail {2})" -f $V.Verdict, $V.Success, $V.Failed)
Write-Output ("    no verdict  : {0}   (a 'Result={{None}}' line is a MISSING verdict)" -f $V.None)
    Write-Output ("    MISSING     : {0}" -f $V.Missing)
    Write-Output ("    render      : {0}   (0 under -nullrhi means ABSENT from the roster, not skipped)" -f $V.Render)
  if ($V.RosterOk) {
    Write-Output ("    roster      : {0} paths enumerated under the banner" -f $V.RosterCount)
    if ($V.RosterMismatch) {
      Write-Output ("    roster MISMATCH: the banner says found={0} but {1} paths were" -f $V.Found, $V.RosterCount)
      Write-Output "                   enumerated. The two disagree and neither is dropped."
    }
  }
  if ($V.Contradiction) {
    Write-Output ("    CONTRADICTION: {0} distinct verdicts exceeds found={1}. The log" -f $V.Verdict, $V.Found)
    Write-Output "                   disagrees with itself; no verdict is claimed."
  }
  Write-Output ("    found=N completed={0} missing={1}" -f $V.Verdict, $V.Missing)

  Write-Output "  --- corroboration only (a marker can be flushed by a crash) ---"
  Write-Output ("    TEST COMPLETE: {0}" -f $V.TestComplete)
  Write-Output ("    Queue Empty  : {0}" -f $V.QueueEmpty)
  Write-Output ("    crash lines  : {0}" -f $V.CrashLines.Count)

  Write-Output ("  STATE          : {0}" -f $V.State)

  if ($V.State -eq 'EMPTY') {
    Write-Output ""
    Write-Output "  FAIL[$($script:EXIT_EMPTY)] EMPTY -- the filter matched ZERO tests. That is a silent skip, not a pass."
    # The quoting receipt. Look at the 'engine saw' line: the value that survives is
    #   -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"     <- OK
    # and the value that arrives when PowerShell split it on spaces is
    #   -ExecCmds=Automation RunTests GrandpaNight+NightWithGrandpa; Quit      <- BROKEN
    # The quotes are the difference, and they are visible right there on the line.
    Write-Output ""
    Write-Output "    Three ways this happens, all seen in this project:"
    Write-Output "      1. unquoted -ExecCmds  -> the value is split on spaces and the"
    Write-Output "         quotes are gone by the time the engine sees it. Compare the"
    Write-Output "         'engine saw' line above: quote characters around RunTests are"
    Write-Output "         REQUIRED. No quotes in that line means the value was split."
    Write-Output "      2. a truncated filter   -> 'GrandpaNight+N' with nothing after it."
    Write-Output "      3. a one-root filter    -> 'GrandpaNight' alone cannot select the"
    Write-Output "         NightWithGrandpa.* tests. The '+' is load-bearing."
    Write-Output ""
    Write-Output "    Measured cost of this: 23 minutes of wall clock on"
    Write-Output "    testrun_b22_nullrhi.log before the run was noticed, against a 3600s"
    Write-Output "    timeout. It looked like a slow machine, not a zero."
  }

  if ($V.State -eq 'INCOMPLETE') {
    Write-Output ""
    Write-Output ("  FAIL[{0}] INCOMPLETE -- found={1} completed={2} missing={3}. THE RUN DID NOT FINISH." -f `
      $script:EXIT_INCOMPLETE, $V.Found, $V.Verdict, $V.Missing)
    Write-Output "    No count from this log may be reported as a result. The tests that"
    Write-Output "    finished are real; the ones that did not are unmeasured, not passing."
    if ($V.MissingNames.Count -gt 0) {
      Write-Output ""
      Write-Output ("    MISSING ({0} of them):" -f $V.MissingNames.Count)
      $V.MissingNames | Select-Object -First 15 | ForEach-Object { Write-Output ("      - {0}" -f $_) }
      if ($V.MissingNames.Count -gt 15) {
        Write-Output ("      ... and {0} more" -f ($V.MissingNames.Count - 15))
      }
    } elseif ($V.Found -gt 0) {
      Write-Output ""
      Write-Output "    Names UNAVAILABLE: this log carries the 'Found N' banner but does not"
      Write-Output "    enumerate the roster under it, so the missing K tests cannot be named."
      Write-Output "    The arithmetic verdict does not depend on the roster; only the names do."
    }
    if ($V.CrashLines.Count -gt 0) {
      Write-Output ""
      Write-Output "    The run died. First fatal lines:"
      $V.CrashLines | Select-Object -First 4 | ForEach-Object { Write-Output ("      ! {0}" -f $_) }
    } elseif ($V.QueueEmpty -gt 0 -and $V.TestComplete -eq 0) {
      Write-Output ""
      Write-Output "    NOTE: a 'Queue Empty' marker IS present with no 'TEST COMPLETE'. That"
      Write-Output "    marker is produced by a shutdown flush, so it does not rescue this run."
      Write-Output "    testrun_after_guard.log is the measured instance: crashed, 16 found,"
      Write-Output "    12 completed, and it still printed the marker."
    }
  }

  if ($V.State -eq 'CONTRADICTORY') {
    Write-Output ""
    Write-Output ("  UNMEASURABLE[{0}] The log reports MORE verdicts than tests found." -f $script:EXIT_INFRA)
    Write-Output "    found and verdict are two different numbers and the second is larger."
    Write-Output "    That is not a result to report and not a failure to blame on the tests."
  }

  if ($V.State -eq 'CRASHED') {
    Write-Output ""
    Write-Output ("  FAIL[{0}] CRASHED -- every found test has a verdict, but the engine hit a" -f $script:EXIT_CRASH)
    Write-Output "    fatal error. A crashed run is not a green run. First fatal lines:"
    $V.CrashLines | Select-Object -First 4 | ForEach-Object { Write-Output ("      ! {0}" -f $_) }
  }

  if ($V.State -eq 'COMPLETE-FAILED') {
    Write-Output ""
    Write-Output ("  FAIL[{0}] COMPLETE but {1} test(s) FAILED. This is a real, finished, red run." -f `
      $script:EXIT_TESTFAIL, $V.Failed)
    Write-Output "  The failing test paths are listed by the caller, from the same copy."
  }

  if ($V.State -eq 'COMPLETE') {
    Write-Output ""
    Write-Output ("  PASS[{0}] COMPLETE -- every one of the {1} found test(s) has a verdict." -f `
      $script:EXIT_PASS, $V.Found)
    Write-Output "  This says nothing about the other population (-nullrhi vs RHI are"
    Write-Output "  different rosters; never pair a count from one with a delta from the other)."
  }
}

# =================================================================================
# -AnalyzeLog : verdict an existing log. Does NOT launch the engine.
# =================================================================================
if ($AnalyzeLog) {
  try {
    $V = Read-AutomationVerdict -Path $AnalyzeLog
  } catch {
    Write-Output ("FATAL: {0}" -f $_.Exception.Message)
    exit $script:EXIT_INFRA
  }
  Write-Output ("analyze: {0}" -f $AnalyzeLog)
  Write-Verdict -V $V -Label ' (analyze)'
  # The failure list needs the raw lines; re-read for them only.
  if ($V.Failed -gt 0) {
    $CL = [System.IO.File]::ReadAllLines($AnalyzeLog)
    Write-Output ""
    Write-Output "  FAILED TESTS:"
    @($CL | Where-Object { $_ -match 'Test Completed' -and $_ -match 'Result=\{(Fail|Failed)' }) |
      Select-Object -First 30 | ForEach-Object { Write-Output ("    $_") }
  }
  Write-Output ("  EXITCODE {0}" -f $V.ExitCode)
  exit $V.ExitCode
}

# =================================================================================
# Run path
# =================================================================================
$exe  = 'E:\fortnite\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$proj = 'E:\GNight\NightWithGrandpa.uproject'
if (-not (Test-Path $exe)) {
  Write-Output "FATAL: no UnrealEditor-Cmd at $exe"
  exit $script:EXIT_INFRA
}

# UBT must not be running, and the editor holds the Live Coding mutex.
Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 4

$suffix = if ($Rhi) { 'rhi' } else { 'nullrhi' }
$log = "E:\GNight\_staging\testrun_${Tag}_${suffix}.log"
if (Test-Path $log) { Remove-Item -LiteralPath $log -Force }

# ⛔ THE -ExecCmds VALUE MUST BE ONE argv ELEMENT, WITH ITS OWN QUOTES.
#
# Measured 2026-10-02, and this is the trap this project has already been bitten by
# twice, so it is written down rather than remembered. Passing it unquoted makes
# PowerShell split it on spaces, and Unreal rebuilds a truncated command line:
#
#   BROKEN : -ExecCmds=Automation RunTests GrandpaNight+N
#   WORKING: -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
#
# The broken form's filter is literally `GrandpaNight+N`, which matches no test.
# It found ZERO tests, printed nothing, and sat there for 60 minutes before the
# timeout killed it -- a silent skip wearing the costume of a hung editor. The
# quotes below are load-bearing. Do not "simplify" them away.
#
# The detector below now catches this as state EMPTY with exit code 3, and the
# 'engine used' line names the truncated filter outright.
$exec = '-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"'

$argList = @(
  "`"$proj`"",
  '-unattended', '-nopause', '-nosplash', '-log', '-NoLiveCoding'
)
# ⛔ -DDC=: the DEFAULT cache graph needs the ZenServer at [::1], and the IPv6
# loopback stack is DOWN on this host (measured 2026-12-09; w18_run.ps1:68-82).
# Without this the editor FATALS at DerivedDataCacheFactory.cpp:357 -- "ZenLocal:
# Unable to reach ZenServer HTTP service at [::1]" -- during boot, before any
# automation banner, so the detector reads state EMPTY with 0 tests found.
# Measured cost: both merged runs of 2026-12-09 11:48-11:50Z exited 3 with
# `engine used: (no banner, so no filter was resolved)` and 4 crash lines.
# Same inline -DDC= value the w18 runner passes every day (BaseEngine.ini:2756-2869);
# the PAK nodes still serve the prebuilt engine shader cache, so no Zen is needed.
$argList += '-DDC=(ProjectPak,InstalledProjectPak,InstalledEnginePak,EnterprisePak,InstalledLocal)'
if (-not $Rhi) { $argList += '-nullrhi' }
# $exec is already a single quoted string; Start-Process passes it through intact.
$argList += $exec
$argList += "-abslog=`"$log`""

Write-Output "=== suite: $suffix  ->  $log ==="
Write-Output ("    filter (requested): Automation RunTests {0}" -f $script:EXPECTED_FILTER)
Write-Output "    filter (AS THE ENGINE WILL SEE IT -- quoted, one argv element):"
Write-Output ("      {0}" -f $exec)

$sw = [System.Diagnostics.Stopwatch]::StartNew()
$p = Start-Process -FilePath $exe -ArgumentList $argList -NoNewWindow -PassThru
$timedOut = $false
if (-not $p.WaitForExit($TimeoutSeconds * 1000)) {
  Write-Output ("FATAL: exceeded {0}s; killing" -f $TimeoutSeconds)
  $timedOut = $true
  try { $p.Kill(); $p.WaitForExit(30000) } catch { }
}
$sw.Stop()

if (-not (Test-Path $log)) {
  Write-Output "FATAL: no log written"
  exit $script:EXIT_INFRA
}

# ⛔ THE ENGINE HOLDS -abslog OPEN UNTIL IT IS FULLY DEAD. Reading it straight after
# Kill() throws "being used by another process", and IF THAT THROW IS SWALLOWED then
# every count below becomes 0 from a null array -- a verdict that looks exactly like
# a clean run and is built on no data at all. Copy first, with a bounded retry, and
# read the COPY.
$copy = "$log.copy"
$got = $false
$lastCopyErr = ''
for ($i = 0; $i -lt 20; $i++) {
  try {
    Copy-Item -LiteralPath $log -Destination $copy -Force -ErrorAction Stop
    $got = $true
    break
  } catch {
    $lastCopyErr = $_.Exception.Message
    Start-Sleep -Milliseconds 1500
  }
}
if (-not $got) {
  Write-Output ("FATAL: log stayed locked by the engine after the process exited: {0}" -f $lastCopyErr)
  exit $script:EXIT_INFRA
}

try {
  $V = Read-AutomationVerdict -Path $copy
} catch {
  Write-Output ("FATAL: {0}" -f $_.Exception.Message)
  exit $script:EXIT_INFRA
}

Write-Verdict -V $V -Label (" ({0})" -f $suffix)

if ($V.Failed -gt 0) {
  Write-Output ""
  Write-Output "  FAILED TESTS:"
  $CL = [System.IO.File]::ReadAllLines($copy)
  @($CL | Where-Object { $_ -match 'Test Completed' -and $_ -match 'Result=\{(Fail|Failed)' }) |
    Select-Object -First 30 | ForEach-Object { Write-Output ("    $_") }
}

if ($timedOut) {
  Write-Output ""
  Write-Output ("  OVERRIDE: the process hit the {0}s timeout and was killed. The log cannot" -f $TimeoutSeconds)
  Write-Output "  be trusted as a finished run whatever its arithmetic says."
  Write-Output ("  EXITCODE {0} (INCOMPLETE)" -f $script:EXIT_INCOMPLETE)
  exit $script:EXIT_INCOMPLETE
}

Write-Output ("  EXITCODE {0}" -f $V.ExitCode)
exit $V.ExitCode