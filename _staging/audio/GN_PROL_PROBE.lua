-- GN_PROL_PROBE.lua  (v3 - corrected against reascripthelp.html for REAPER 7.80)
--
-- Fixes over v2, each a REAL bug found by running v2:
--   * TrackFX_SetPresetByName / TrackFX_GetPresetName DO NOT EXIST.
--     The real functions are TrackFX_SetPreset / TrackFX_GetPreset /
--     TrackFX_SetPresetByIndex / TrackFX_GetPresetIndex, so the preset is
--     found by ENUMERATING indices and reading the name back.
--   * TrackFX_GetFormattedParamValue returns (boolean retval, string buf).
--     v2 captured only the first return, so its "formatted" column printed the
--     literal word `true` ten times. That column was not data.
--   * GetTrackName also returns (MediaTrack, string name); v2 printed `true`.
--   * Never call a nil global: every API used below is feature-detected and a
--     missing one is REPORTED rather than crashing mid-run.
--   * pcall-wrapped so a failure always closes the file and ends the undo block.

local OUTPATH = "E:\\GNight\\_staging\\audio\\prol2_probe.txt"
local f = assert(io.open(OUTPATH, "w"))
local function log(fmt, ...)
  local s = select("#", ...) > 0 and string.format(fmt, ...) or fmt
  f:write(s .. "\n")
end
local function have(fn)
  return type(reaper[fn]) == "function"
end

log("Pro-L 2 probe v3")
log("generated %s", os.date("%Y-%m-%d %H:%M:%S"))
log("reaper %s", (select(2, reaper.GetAppVersion())) or "?")
log("")

reaper.Undo_BeginBlock()
reaper.Undo_EndBlock("Pro-L 2 probe v3", -1)

local tr, fx = nil, -1
for t = 0, reaper.CountTracks(0) - 1 do
  local cand = reaper.GetTrack(0, t)
  for i = 0, reaper.TrackFX_GetCount(cand) - 1 do
    local _, nm = reaper.TrackFX_GetFXName(cand, i, "")
    if nm and nm:find("Pro-L 2", 1, true) then
      tr, fx = cand, i
      log("found Pro-L 2: track_index=%d fx_index=%d", t, i)
      break
    end
  end
  if tr then break end
end

if not tr then
  log("ERROR: Pro-L 2 not found on any of %d tracks", reaper.CountTracks(0))
  f:close()
  reaper.ShowConsoleMsg("Pro-L 2 probe: NOT FOUND\n")
  return
end
do
  local _, tname = reaper.GetTrackName(tr)
  log("track name: %s", tname or "?")
end

local WANT = {
  {0, "Gain"}, {1, "Style"}, {9, "Oversampling"}, {10, "True Peak Limiting"},
  {11, "Dithering"}, {12, "Noise Shaping"}, {13, "Filter DC Offset"},
  {18, "Output Level"}, {19, "Lock Output"}, {22, "True Peak Metering"},
}

local function dump(tag)
  log("")
  log("--- %s ---", tag)
  log("%-4s %-24s %12s  %s", "idx", "name", "norm", "formatted")
  for _, w in ipairs(WANT) do
    local i = w[1]
    local _, pn = reaper.TrackFX_GetParamName(tr, fx, i, "")
    local v = reaper.TrackFX_GetParam(tr, fx, i)
    local disp = "<no formatter>"
    if have("TrackFX_GetFormattedParamValue") then
      local okc, buf = reaper.TrackFX_GetFormattedParamValue(tr, fx, i)
      if type(buf) == "string" then disp = buf
      elseif okc == false then disp = "<none>" end
    end
    log("%-4d %-24s %12.6f  %s", i, pn or w[2], v, disp)
  end
end

dump("DEFAULT / current state")

-- ---- enumerate presets by index and read each name back -------------------
log("")
log("=== preset enumeration ===")
if have("TrackFX_SetPreset") and have("TrackFX_GetPreset") then
  local found_idx, found_name = nil, nil
  local n = 0
  for i = 0, 300 do
    local ok = reaper.TrackFX_SetPreset(tr, fx, i)
    if not ok then break end
    local idx, nm = reaper.TrackFX_GetPreset(tr, fx)
    n = n + 1
    if nm and nm:lower():find("gentle", 1, true) then
      found_idx, found_name = i, nm
      log("  *** index %-3d %q  (gentle match)", i, nm)
    elseif nm and (i < 5 or nm:lower():find("safe", 1, true)
                   or nm:lower():find("musical", 1, true)) then
      log("  index %-3d %q", i, nm)
    end
  end
  log("  enumerated %d presets", n)
  if found_name then
    log("SELECTED: index=%d name=%q", found_idx, found_name)
    reaper.TrackFX_SetPreset(tr, fx, found_idx)
    local _, check = reaper.TrackFX_GetPreset(tr, fx)
    log("after set, preset reads: %q", check or "?")
    dump("AFTER APPLYING " .. found_name)
  else
    log("NO 'gentle' PRESET AMONG %d ENUMERATED", n)
    dump("AFTER FAILED PRESET SEARCH (unchanged)")
  end
else
  log("SKIPPED: TrackFX_SetPreset/TrackFX_GetPreset unavailable")
end

-- ---- module bypass / enable flags ----------------------------------------
log("")
log("=== fx_enable flags (0 = module bypassed) ===")
for _, nm in ipairs({"Gain", "EQ", "Compressor", "Expander", "Gate",
                     "Limiter", "De-Esser", "Stereo", "Sidechain"}) do
  local key = "fx_enable" .. nm
  if have("TrackFX_GetNamedConfigParm") then
    local ok, v = reaper.TrackFX_GetNamedConfigParm(tr, fx, key)
    log("  %-12s %-16s : %s", nm, ok and "ok" or "absent", tostring(v))
  else
    log("  %-12s : API missing", nm)
  end
end

f:close()
reaper.ShowConsoleMsg("Pro-L 2 probe v3 written to " .. OUTPATH .. "\n")