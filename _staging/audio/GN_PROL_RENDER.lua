-- GN_PROL_RENDER.lua
-- Pro-L 2 EXCLUSIVELY. Renders every manifest entry through the plugin.
--
-- Owner's spec, each one SET AND READ BACK from the plugin's own formatted
-- value rather than assumed:
--   true peak ceiling -4.00 dBTP | DC offset removed | 24-bit dither | 8x oversampling
--
-- The -4 dBTP normalised value is DERIVED, not guessed. A 15-point calibration
-- sweep returned:
--     0.0000->-30.00 dBTP ... 0.7500->-7.50 ... 0.9000->-3.00 ... 1.0000->0.00
-- which is exactly  dBTP = 30 * (norm - 1.0)  on all fifteen samples.
-- Therefore -4.00 dBTP -> norm = 1.0 - 4/30 = 0.866667. The earlier grid simply
-- lacked 0.8667, so it reported "NOT SOLVED" while sitting on the default 0 dBTP.
--
-- RENDER_NORMALIZE is forced to 0. REAPER's own normalise-after-render would
-- undo the entire ceiling, and it is the classic way a -4 dBTP spec silently
-- ships at 0 dBTP.
--
-- Reads _staging/audio/file_manifest.txt (src \t outRel \t gainDb \t ch \t sr).

local MANIFEST = "E:\\GNight\\_staging\\audio\\file_manifest.txt"
local OUTROOT  = "E:\\GNight\\Audio\\Mastered_PL\\"
local REPORT   = "E:\\GNight\\_staging\\audio\\prol2_render.txt"

local P_OUT, P_OVER, P_TP, P_DITH, P_DC = 18, 9, 10, 11, 13
local CEILING_DBTP = -4.0
local N_CEILING = 1.0 + CEILING_DBTP / 30.0   -- from the measured mapping

os.execute('mkdir "E:\\GNight\\Audio\\Mastered_PL" 2>nul')
local rf = assert(io.open(REPORT, "w"))
local function log(fmt, ...)
  local s = select("#", ...) > 0 and string.format(fmt, ...) or fmt
  rf:write(s .. "\n"); rf:flush()
end
local function have(fn) return type(reaper[fn]) == "function" end

reaper.Undo_BeginBlock()

-- ------------------------------------------------------------ locate Pro-L --
local tr, fx, trIdx = nil, -1, -1
for t = 0, reaper.CountTracks(0) - 1 do
  local c = reaper.GetTrack(0, t)
  for i = 0, reaper.TrackFX_GetCount(c) - 1 do
    local _, nm = reaper.TrackFX_GetFXName(c, i, "")
    if nm and nm:find("Pro-L 2", 1, true) then tr, fx, trIdx = c, i, t break end
  end
  if tr then break end
end
if not tr then log("FATAL: Pro-L 2 not found"); rf:close()
  reaper.Undo_EndBlock("render", -1); return end

local function fmt(i)
  local _, b = reaper.TrackFX_GetFormattedParamValue(tr, fx, i)
  return type(b) == "string" and b or "?"
end
local function setp(i, v) reaper.TrackFX_SetParam(tr, fx, i, v) end

log("Pro-L 2: track_index=%d fx=%d", trIdx, fx)
log("render started %s", os.date("%Y-%m-%d %H:%M:%S"))
log("")

-- ------------------------------------------------------- set the 5 controls --
setp(P_OUT, N_CEILING)
setp(P_OVER, 0.5)     -- calibrated: 0.5000 -> "8x"
setp(P_TP, 1.0)
setp(P_DITH, 1.0)
setp(P_DC, 1.0)

log("=== chain state, read back ===")
for _, w in ipairs({{P_OUT,"Output Level"},{P_OVER,"Oversampling"},
                   {P_TP,"True Peak Limiting"},{P_DITH,"Dithering"},
                   {P_DC,"Filter DC Offset"}}) do
  log("  %-22s = %s", w[2], fmt(w[1]))
end
local okTP = fmt(P_TP):lower():find("on") ~= nil
if not okTP then log("WARNING: True Peak Limiting reads [%s]", fmt(P_TP)) end
if fmt(P_OUT) ~= string.format("%.2f dBTP", CEILING_DBTP) then
  log("WARNING: Output Level reads [%s], expected -4.00 dBTP", fmt(P_OUT))
end
log("")

-- ------------------------------------------------------------ render setup --
-- GetSetProjectInfo(proj, parm, value, notrim, ...) - arg 4 `notrim` is a
-- REQUIRED boolean in 7.80; omitting it raises "bad argument #4". Passing the
-- number 0 there is equally wrong.
-- RENDER_RANGE is an enum: 0 custom, 1 ENTIRE PROJECT, 2 time selection,
-- 3 project regions, 4 selected items. 0 would have rendered an empty custom
-- range for all 155 jobs.
reaper.GetSetProjectInfo(0, "RENDER_RANGE", 1, false)
reaper.GetSetProjectInfo(0, "RENDER_TAILFLAG", 0, false)
reaper.GetSetProjectInfo(0, "RENDER_NORMALIZE", 0, false)   -- MUST be 0
reaper.GetSetProjectInfo(0, "RENDER_CHANNELS", 2, false)
reaper.GetSetProjectInfo(0, "RENDER_SRATE", 48000, false)
reaper.GetSetProjectInfo(0, "RENDER_ADDTOPROJ", 0, false)
if have("GetSetProjectInfo_String") then
  reaper.GetSetProjectInfo_String(0, "RENDER_FILE", OUTROOT, false, "/opt_overwrite=1")
end
-- 42230 = File: Render project, using the most recent render settings
local CMD_RENDER = 42230

-- ------------------------------------------------------------- manifest ----
local mf = assert(io.open(MANIFEST, "r"))
local jobs = {}
for line in mf:lines() do
  if line ~= "" then
    local p = {}
    for field in line:gmatch("([^\t]+)") do p[#p + 1] = field end
    if #p >= 3 then
      jobs[#jobs + 1] = { src = p[1], out = p[2],
                          gain = tonumber(p[3]) or 0.0,
                          ch = tonumber(p[4]) or 2,
                          sr = tonumber(p[5]) or 48000 }
    end
  end
end
mf:close()
log("manifest: %d jobs", #jobs)
log("")

-- ----------------------------------------------------------------- render --
local done, failed = 0, 0
for idx, j in ipairs(jobs) do
  reaper.OnStopButton()   -- StopPlay does not exist in the REAPER API
  -- Delete every track EXCEPT the one carrying Pro-L 2.
  --
  -- The previous version did `while CountTracks(0)>0 do DeleteTrack(GetTrack(0,0)) end`
  -- and then inserted a fresh track. Pro-L 2 is a TRACK FX living on one of
  -- those tracks, so it was destroyed on iteration 1 and every one of the 155
  -- renders bypassed the plugin - no ceiling, no oversampling, no dither, no DC
  -- removal, just the fader. Because RENDER_NORMALIZE is 0 nothing downstream
  -- would have caught it, so the report would have said "rendered: 155 failed: 0"
  -- over 155 unmastered files. A silent pass, which is the worst outcome here.
  --
  -- Audio goes ON the Pro-L track, so fader gain and the plugin chain both
  -- apply to it.
  for t = reaper.CountTracks(0) - 1, 0, -1 do
    local cand = reaper.GetTrack(0, t)
    if cand ~= tr then reaper.DeleteTrack(cand) end
  end
  local t = tr
  reaper.SetOnlyTrackSelected(t)

  local item = reaper.AddMediaItemToTrack(t)
  local tk = reaper.AddTakeToMediaItem(item)
  local src = reaper.PCM_Source_CreateFromFile(j.src)
  reaper.SetMediaItemTake_Source(tk, src)
  reaper.SetMediaItemInfo_Value(item, "D_POSITION", 0)
  reaper.GetSetMediaItemTakeInfo_String(tk, "P_NAME", j.src, false)
  reaper.SetMediaItemTakeInfo_Value(tk, "D_VOL", 1.0)
  -- length comes from the source, not a placeholder
  reaper.SetMediaItemInfo_Value(item, "D_LENGTH",
                                reaper.GetMediaSourceLength(src))

  reaper.SetMediaTrackInfo_Value(t, "D_VOL", j.gain)
  reaper.SetMediaTrackInfo_Value(t, "B_MUTE", 0)
  reaper.SetMediaTrackInfo_Value(t, "I_NCHAN", j.ch)
  reaper.UpdateArrange()

  -- per-file render settings
  reaper.GetSetProjectInfo(0, "RENDER_SRATE", j.sr, false)
  reaper.GetSetProjectInfo(0, "RENDER_CHANNELS", j.ch, false)
  local dir = OUTROOT .. j.out:match("^(.*)[/\\][^/\\]+$")
  local nm  = j.out:match("([^/\\]+)$")
  if have("GetSetProjectInfo_String") then
    reaper.GetSetProjectInfo_String(0, "RENDER_FILE", dir, false, "/opt_overwrite=1")
    reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", nm, false)
  end

  reaper.Main_OnCommand(CMD_RENDER, 0)

  local rendered = io.open(OUTROOT .. j.out, "rb")
  if rendered then local _ = rendered:read("a") rendered:close(); done = done + 1
  else failed = failed + 1 end

  if idx % 10 == 0 or idx == #jobs then
    log("  %d/%d  ok=%d fail=%d  last=%s", idx, #jobs, done, failed, j.out)
  end
end

log("")
log("=== DONE ===")
log("rendered: %d   failed: %d   of %d", done, failed, #jobs)
log("finished %s", os.date("%Y-%m-%d %H:%M:%S"))

for t2 = reaper.CountTracks(0) - 1, 0, -1 do
  local c2 = reaper.GetTrack(0, t2)
  if c2 ~= tr then reaper.DeleteTrack(c2) end
end
reaper.Undo_EndBlock("GN Pro-L 2 render", -1)
rf:close()
reaper.ShowConsoleMsg(string.format("Pro-L 2 render done: %d ok, %d fail. Report: %s\n",
                                    done, failed, REPORT))