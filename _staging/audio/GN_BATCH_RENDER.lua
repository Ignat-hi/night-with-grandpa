-- GN_BATCH_RENDER.lua
-- Renders every generated job project through REAPER, inside the app so
-- Main_OnCommand's non-modal render path works.
--
-- WHY THIS SHAPE. The failure history, all of it measured:
--   * `reaper.exe project.rpp -renderproject` times out in this build, even with
--     REAPER fully closed and a valid project.
--   * `LENGTH 0` made REAPER reject the item on load and raise a modal
--     "Project Load Warning" for an unrecognised ITEM token, blocking the main
--     thread and therefore the bridge. That zero was the root cause.
--   * `<SOURCE base64("NOTEMPTYSRC")` was a placeholder with no audio, which is
--     why 153 renders came out as pure digital silence.
--   * `<SOURCE FILE "path">` on one line registers a source TYPE of "FILE",
--     which is not a type, so items went OFFLINE. Canonical form is
--     `<SOURCE WAVE` + `FILE "path"` + `>`.
--   * `<ITEM>` at project scope instead of inside `<TRACK>` is discarded
--     silently, so 155 renders could report success over zero audio.
--   * The render sample rate lives in `RENDER_FMT` field 3, not `RENDER_SRATE`.
--   * `os.clock()` is PROCESS CPU TIME on Windows. REAPER had burned 4220
--     CPU-seconds in an 89-minute GUI session, so a CPU-based guard fired on
--     iteration 1 and the batch reported `0 rendered, 0 failed`.
--
-- Owner spec for the 7.1.4 path, applied per Pro-L instance after load because
-- the serialised FX state carries whatever was last saved (16x, -3.0 dBTP):
--     Gullfoss Master > Pro-L 2 (x8) > Halo Upmix > INTENSITY 2 > Pro-L 2 (x4)
-- with a -4.00 dBTP ceiling on both Pro-L instances.
--
-- The success counter STATS each output. A count is not evidence: the earlier
-- `done = done + 1` was unconditional and would have printed "rendered: 155
-- failed: 0" over 153 silent files.

local JOBDIR = "E:\\GNight\\_staging\\audio\\rpp\\"
local REPORT = "E:\\GNight\\_staging\\audio\\batch_render.txt"

local P_OUT, P_OVER, P_TP, P_DITH, P_DC = 18, 9, 10, 11, 13
local N_CEIL = 1.0 + (-4.0) / 30.0   -- measured: dBTP = 30 * (norm - 1)
local N_OS_8X, N_OS_4X = 0.5, 0.25

local T0 = os.time()
local MAXSEC = 7200
local MAXJOBS = tonumber(os.getenv("GN_MAXJOBS") or "") or 9999

local rf = assert(io.open(REPORT, "w"))
local function log(fmt, ...)
  local s = select("#", ...) > 0 and string.format(fmt, ...) or fmt
  rf:write(s .. "\n"); rf:flush()
end

-- ------------------------------------------------------------- gather jobs --
local files = {}
local p = io.popen('dir /b "' .. JOBDIR .. 'job_*.rpp" 2>nul')
if p then
  for line in p:lines() do
    if line ~= "" then files[#files + 1] = JOBDIR .. line end
  end
  p:close()
end
table.sort(files)

-- Read each project's OWN RENDER_FILE + RENDER_PATTERN so the verification
-- stats the file REAPER was told to write, never a path we guessed.
local jobs = {}
for _, jp in ipairs(files) do
  local dir, pat = nil, nil
  local fh = io.open(jp, "r")
  if fh then
    for line in fh:lines() do
      if not dir then dir = line:match('^%s*RENDER_FILE%s+"(.*)"') end
      if not pat then pat = line:match('^%s*RENDER_PATTERN%s+"(.*)"') end
    end
    fh:close()
  end
  jobs[#jobs + 1] = {
    path = jp,
    outpath = string.format("%s/%s", (dir or ""):gsub("\\", "/"), pat or "?"),
  }
end

log("GN batch render")
log("started %s", os.date("%Y-%m-%d %H:%M:%S"))
log("jobs: %d", #jobs)
log("sample target: %s", jobs[1] and jobs[1].outpath or "n/a")
log("")

local done, failed, noprol = 0, 0, 0

for i, j in ipairs(jobs) do
  if (os.time() - T0) > MAXSEC then
    log("TIME LIMIT (wall clock) reached at job %d", i)
    break
  end
  if i > MAXJOBS then
    log("GN_MAXJOBS cap %d reached, stopping", MAXJOBS)
    break
  end

  reaper.Main_openProject(j.path)

  -- Apply the owner's spec to every Pro-L instance on the project.
  local cnt = 0
  for t = 0, reaper.CountTracks(0) - 1 do
    local c = reaper.GetTrack(0, t)
    for k = 0, reaper.TrackFX_GetCount(c) - 1 do
      local _, nm = reaper.TrackFX_GetFXName(c, k, "")
      if nm and nm:find("Pro-L 2", 1, true) then
        cnt = cnt + 1
        local osn = (cnt == 1) and N_OS_8X or N_OS_4X
        reaper.TrackFX_SetParam(c, k, P_OUT, N_CEIL)
        reaper.TrackFX_SetParam(c, k, P_OVER, osn)
        reaper.TrackFX_SetParam(c, k, P_TP, 1.0)
        reaper.TrackFX_SetParam(c, k, P_DITH, 1.0)
        reaper.TrackFX_SetParam(c, k, P_DC, 1.0)
      end
    end
  end

  if cnt == 0 then
    noprol = noprol + 1
    failed = failed + 1
    log("  %d/%d NO Pro-L FOUND %s", i, #jobs, j.outpath)
  else
    reaper.Main_OnCommand(42230, 0)
    -- PROVE a file was written.
    local fh = io.open(j.outpath, "rb")
    local sz = 0
    if fh then sz = fh:seek("end"); fh:close() end
    if sz > 4096 then
      done = done + 1
    else
      failed = failed + 1
      log("  %d/%d EMPTY OUTPUT (%d B) %s", i, #jobs, sz, j.outpath)
    end
  end

  if i % 5 == 0 or i == #jobs then
    log("  %d/%d rendered=%d failed=%d noprol=%d", i, #jobs, done, failed, noprol)
  end
end

log("")
log("=== DONE ===")
log("rendered: %d   failed: %d   no-pro-l: %d   of %d", done, failed, noprol, #jobs)
log("finished %s", os.date("%Y-%m-%d %H:%M:%S"))
rf:close()
reaper.ShowConsoleMsg(string.format("Batch render done: %d rendered, %d failed\n",
                                    done, failed))