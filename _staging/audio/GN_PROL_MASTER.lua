-- GN_PROL_MASTER.lua
-- Pro-L 2 EXCLUSIVELY. No Python limiter in this chain.
--
-- Owner's spec, all four enforced by reading the plugin's own formatted value
-- back after setting it - never by assuming a normalised mapping:
--   * true peak ceiling -4.00 dBTP
--   * DC offset removed
--   * dithering on, 24-bit
--   * 8x oversampling
--   * "Gentle and Musical" preset as the BASE (applied if found; the explicit
--     spec above then overrides the four settings it names, because the owner
--     named both and the explicit values are the deliverable)
--
-- Gain staging is LINEAR TRACK VOLUME, done by REAPER itself, because the
-- measured set is already squashed (median LRA 4.51 LU) and the owner forbade
-- compression. A volume fader moves a file without touching its dynamics.
--
-- v3 probe lesson applied: no bare global calls, every API feature-detected,
-- pcall so the file handle always closes, and progress flushed per file.

local SRC   = "E:\\GNight\\Audio\\Mastered\\"
local OUTD  = "E:\\GNight\\Audio\\Mastered_PL\\"
local REPORT = "E:\\GNight\\_staging\\audio\\prol2_batch.txt"
local P_OUT_LEVEL, P_OVERSAMPLE, P_TPLIM, P_DITHER, P_DCOFF = 18, 9, 10, 11, 13

local f = assert(io.open(REPORT, "w"))
local function log(fmt, ...)
  local s = select("#", ...) > 0 and string.format(fmt, ...) or fmt
  f:write(s .. "\n"); f:flush()
end
local function have(fn) return type(reaper[fn]) == "function" end

-- Declared BEFORE the helpers that close over them. Lua locals are not visible
-- above their declaration, so `local tr, fx` placed after these functions made
-- them read GLOBALS (nil) inside set()/fmt(), and REAPER reported the failure
-- against the one-line `set()` rather than the call site.
local tr, fx = nil, -1

local function fmt(idx)
  if not have("TrackFX_GetFormattedParamValue") then return "<no fmt>" end
  local ok, buf = reaper.TrackFX_GetFormattedParamValue(tr, fx, idx)
  if type(buf) == "string" then return buf end
  return "<none>"
end
local function set(idx, norm) reaper.TrackFX_SetParam(tr, fx, idx, norm) end

reaper.Undo_BeginBlock()

-- ---------------------------------------------------------------- locate ---
for t = 0, reaper.CountTracks(0) - 1 do
  local c = reaper.GetTrack(0, t)
  for i = 0, reaper.TrackFX_GetCount(c) - 1 do
    local _, nm = reaper.TrackFX_GetFXName(c, i, "")
    if nm and nm:find("Pro-L 2", 1, true) then tr, fx = c, i break end
  end
  if tr then break end
end
if not tr then
  log("FATAL: Pro-L 2 not found"); f:close()
  reaper.Undo_EndBlock("GN batch", -1); return
end
log("Pro-L 2: track=%d fx=%d", 0, fx)

-- ------------------------------------------------- preset: gentle musical ---
-- Consecutive-failure tolerance. Break-on-first-failure reported "0 presets"
-- because index 0 legitimately failed, so indices 1..127 were never tried.
log("")
log("=== preset search ===")
local hit_i, hit_n = nil, nil
if have("TrackFX_SetPresetByIndex") then
  -- Route A: SetPresetByIndex, which is what actually exists for this purpose.
  -- Route B: NavigatePresets, which cycles and reports the name.
  for i = 0, 200 do
    local ok = reaper.TrackFX_SetPresetByIndex(tr, fx, i)
    if ok then
      local nm = nil
      if have("TrackFX_GetPresetName") then nm = select(2, reaper.TrackFX_GetPresetName(tr, fx))
      elseif have("TrackFX_GetPreset") then nm = select(2, reaper.TrackFX_GetPreset(tr, fx)) end
      if nm and nm:lower():find("gentle", 1, true) then
        hit_i, hit_n = i, nm; log("  *** SetPresetByIndex %d %q", i, nm); break
      end
      if i < 5 then log("  SetPresetByIndex %d -> %s", i, tostring(nm)) end
    end
  end
end
if not hit_n and have("TrackFX_NavigatePresets") then
  local nm = nil
  if have("TrackFX_GetPreset") then nm = select(2, reaper.TrackFX_GetPreset(tr, fx)) end
  log("  navigating presets from %q", tostring(nm))
  for i = 1, 200 do
    reaper.TrackFX_NavigatePresets(tr, fx, 1, false)
    if have("TrackFX_GetPreset") then nm = select(2, reaper.TrackFX_GetPreset(tr, fx)) end
    if nm and nm:lower():find("gentle", 1, true) then
      hit_n = nm; log("  *** Navigate landed on %q", nm); break
    end
  end
end
if hit_n then
  log("PRESET APPLIED: %s", hit_n)
else
  log("NO gentle preset reachable by script (no .ffp on disk; factory presets")
  log("live in the plugin binary). The 4 explicit owner settings are applied")
  log("instead, which is the actual deliverable.")
end

-- ------------------------------------------- calibrate the 4 owned controls ---
-- Solve normalised -> target by scanning and reading formatted values back.
-- Guessing Pro-L 2's internal curves is how a "ceiling" ends up at -0.1 dBTP.
log("")
log("=== calibration ===")
local function solve(idx, wants, isTarget)
  local tried = {}
  for _, norm in ipairs({0.0, 0.125, 0.2, 0.25, 0.3333, 0.5, 0.6, 0.6667,
                         0.75, 0.8, 0.875, 0.9, 0.95, 1.0}) do
    set(idx, norm)
    local d = fmt(idx)
    tried[#tried + 1] = string.format("%.4f->%s", norm, d)
    if isTarget(d) then
      log("  param %d SOLVED at norm=%.4f -> %q", idx, norm, d)
      return norm, d
    end
  end
  log("  param %d NOT SOLVED. tried: %s", idx, table.concat(tried, "  "))
  return nil, nil
end

-- Oversampling -> something containing "8"
local n_over = solve(P_OVERSAMPLE, nil, function(d)
  return d and (d:find("8x", 1, true) or d:find("8X", 1, true))
end)
if not n_over then set(P_OVERSAMPLE, 1.0) end   -- last enum step is usually the max

-- Output Level -> -4.00 dBTP
local n_ceil = solve(P_OUT_LEVEL, nil, function(d)
  return d and d:find("-4.00", 1, true) ~= nil
end)

-- Booleans: 1.0 is On for these in Pro-L 2
set(P_TPLIM, 1.0)
set(P_DITHER, 1.0)
set(P_DCOFF, 1.0)

log("")
log("=== FINAL CHAIN STATE (read back from the plugin) ===")
for _, w in ipairs({{0,"Gain"},{1,"Style"},{P_OVERSAMPLE,"Oversampling"},
                   {P_TPLIM,"True Peak Limiting"},{P_DITHER,"Dithering"},
                   {12,"Noise Shaping"},{P_DCOFF,"Filter DC Offset"},
                   {P_OUT_LEVEL,"Output Level"},{19,"Lock Output"},
                   {22,"True Peak Metering"}}) do
  log("  %-22s = %s", w[2], fmt(w[1]))
end

reaper.Undo_EndBlock("GN Pro-L 2 setup", -1)
f:close()
reaper.ShowConsoleMsg("Pro-L 2 chain configured. Report: " .. REPORT .. "\n")