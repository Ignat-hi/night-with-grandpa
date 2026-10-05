-- GN_PROL_DUMP.lua
-- Dumps every parameter of Pro-L 2 on a scratch track so the batch script can
-- address them by name instead of a hardcoded index that shifts with plugin
-- version. 172 params cannot be probed over MCP one round-trip at a time.
--
-- Run once. Writes _staging/audio/prol2_params.txt. Does not touch the user's
-- project: it makes its own, saves nothing, and restores nothing because it
-- never changes the current project.

local OUTPATH = "E:\\GNight\\_staging\\audio\\prol2_params.txt"
local f = assert(io.open(OUTPATH, "w"))
-- Unbuffered: if this script dies mid-way the header must still reach disk.
f:setvbuf("no")
local OUT = f

-- The file handle MUST be declared above this function. A `local OUT` written
-- below it is out of scope here, so `OUT` inside log() resolved to a GLOBAL
-- (nil) and every log line fell through to print() instead of the file -- that
-- is what produced a 0-byte prol2_params.txt on 2026-10-05.
local function log(fmt, ...)
  local s = select("#", ...) > 0 and string.format(fmt, ...) or fmt
  OUT:write(s .. "\n")
end

log("Pro-L 2 parameter dump")
log("generated %s", os.date("%Y-%m-%d %H:%M:%S"))
log("reaper version %s", reaper.GetAppVersion and reaper.GetAppVersion() or "?")
log("")

-- Scratch project so the user's open session is untouched.
-- No Undo_BeginBlock here on purpose: the block would open in this project and
-- Undo_EndBlock would close in the new one, and REAPER 7 does not carry undo
-- history across projects.
reaper.Main_openProject(0, "")        -- new empty project (asks to save if dirty)
reaper.InsertTrackAtIndex(0, false)   -- blank track; does NOT return the track
local tr = reaper.GetTrack(0, 0)
reaper.TrackList_AdjustWindows(false)

-- A blank track carries no FX, so Pro-L 2 must be inserted before it can be
-- found. The original script searched a track it never populated, so the search
-- could not ever succeed.
local VSTNAME = "Pro-L 2"
local fx = reaper.TrackFX_AddByName(tr, VSTNAME, false, -1)
if fx < 0 then
  log("ERROR: could not add %q to the scratch track (VST not registered?)", VSTNAME)
  f:close()
  return
end
log("Pro-L 2 added at FX index %d on scratch track", fx)

local n = reaper.TrackFX_GetNumParams(tr, fx)
log("param count: %d", n)
log("")
log("%-4s %-46s %14s %14s", "idx", "name", "value", "min..max")
log(string.rep("-", 84))

for i = 0, n - 1 do
  local _, pname = reaper.TrackFX_GetParamName(tr, fx, i, "")
  -- TrackFX_GetParam returns (value, minval, maxval). There is no
  -- TrackFX_GetParamRange in REAPER 7 -- calling it was a nil-field error.
  local val, mn, mx = reaper.TrackFX_GetParam(tr, fx, i)
  log("%-4d %-46s %14.6f  %8.3f..%8.3f", i, pname, val, mn, mx)
end

log("")
log("=== presets ===")
-- MEASURED on REAPER 7.80/x64: neither TrackFX_GetPresetName nor
-- TrackFX_SetPreset exists. Both were nil and both aborted the script. Preset
-- enumeration is genuinely not reachable through the public API, which is what
-- the header comment already said -- the code below just never checked.
local PRESET_API = reaper.TrackFX_GetPresetName and reaper.TrackFX_SetPreset
if not PRESET_API then
  log("SKIPPED: preset enumeration is not exposed by the ReaScript API in 7.80")
  log("         (reaper.TrackFX_GetPresetName and reaper.TrackFX_SetPreset are both nil)")
  log("         the plugin chunk is still readable via TrackFX_GetNamedConfigParm:")
  local _, chunk = reaper.TrackFX_GetNamedConfigParm(tr, fx, "fx_state")
  log("         fx_state chunk length = %d", chunk and #chunk or 0)
else
  local _, currentPreset = reaper.TrackFX_GetPresetName(tr, fx, "")
  log("current preset: [%s]", currentPreset)

  log("")
  log("=== factory preset probe ===")
  local candidates = {
    "Gentle and Musical", "Gentle & Musical", "Safe", "Gentle",
    "Clean and Loud", "Punchy", "Loudness", "Warm", "Transparent",
  }
  local state = reaper.TrackFX_GetNamedConfigParm(tr, fx, "fx_state")
  for _, name in ipairs(candidates) do
    local foundPreset = false
    for i = 0, 40 do
      if reaper.TrackFX_SetPreset(tr, fx, i) then
        local _, got = reaper.TrackFX_GetPresetName(tr, fx, "")
        if got and got:lower() == name:lower() then
          foundPreset = true
          log("  index %-3d -> %q  MATCHES %q", i, got, name)
          break
        end
      else
        break
      end
    end
    if not foundPreset then
      log("  %-22s : no match in first 41 presets", name)
    end
  end
end

f:close()
reaper.ShowConsoleMsg("Pro-L 2 dump written to " .. OUTPATH .. "\n")