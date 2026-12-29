-- NUGA-CEL! (SLPM-55193) in-game String Viewer for Phase 2 / 5 / 8.
-- Displays any list of strings through the game's own OP 0x00CD dialogue box (0x001CCD44 -> 0x002032D0),
-- logs "TEXT <id> f<frame> <hex>" for textcover.py, and writes one PNG shot per string.
--
-- Usage via emu.py (or tools/debug/viewer.py):
--   emu.py ROM --out DIR --script tools/debug/viewer.lua --var "STRINGS_FILE=[[abs/strings.tsv]]" --frames 3000
--   STRINGS_FILE rows: id<TAB>hex_bytes   (raw cp932/ASCII bytes in hex, no NUL)
--   Or single string:  --var "STRING_ID='test_01'" --var "STRING_HEX='48656C6C6F'"
--   Optional: --var SETTLE_FRAMES=16 (frames to wait per string after box open; first string waits 35)
--   Optional: --state-in work/states/ev_dialogue.p2s (skips cold boot)

local items = {}

local function hex_to_bytes(h)
  return (h:gsub("%x%x", function(b) return string.char(tonumber(b, 16)) end))
end

if STRINGS_FILE and STRINGS_FILE ~= "" then
  local f = assert(io.open(STRINGS_FILE, "rb"))
  for line in f:lines() do
    line = line:gsub("\r$", "")
    if line ~= "" and not line:match("^#") then
      local id, hex = line:match("^([^\t]+)\t(%x*)$")
      if id and hex then
        items[#items + 1] = { id = id, hex = hex, raw = hex_to_bytes(hex) }
      end
    end
  end
  f:close()
elseif STRING_HEX then
  items[1] = { id = STRING_ID or "0001", hex = STRING_HEX, raw = hex_to_bytes(STRING_HEX) }
end

assert(#items > 0, "viewer.lua: no strings loaded (set STRINGS_FILE or STRING_HEX)")

local warped = STATE_IN ~= nil and STATE_IN ~= ""
local thread_ptr = nil
local idx = 0
local wait_frames = 0
local active = false
local settle = SETTLE_FRAMES or 22

-- Cold boot straight to 05_EVENT:3 (dialogue box opens immediately on first line)
L.on_exec(0x0012771C, function()
  if not warped then
    warped = true
    local sd = pcsx2.read32(0x00393AB0)
    pcsx2.write32(sd + 0x10F1C, 5)
    pcsx2.write32(sd + 0x10F20, 3)
  end
end)

-- Capture the active STCM2L script thread pointer on OP 0x00CD entry
L.on_exec(0x001CCA00, function()
  thread_ptr = pcsx2.get_reg("a0")
end)

-- Swap text buffer right before OP 0x00CD calls SetText(box, $a1) at 0x001CCD44
L.on_exec(0x001CCD44, function()
  if idx < #items then
    idx = idx + 1
    local it = items[idx]
    local a1 = pcsx2.get_reg("a1")
    local s = {}
    for i = 0, 127 do
      local b = pcsx2.read8(a1 + i)
      if b == 0 or b > 127 then break end
      s[#s+1] = string.char(b)
    end
    -- SetText receives a formatted bubble. Keep the engine's scale and
    -- inset, otherwise line one sits above the top of the balloon.
    local prefix = table.concat(s):match("^(#Scale%[[^%]]+%]#Speed%[[^%]]+%]#Pos%[[^%]]+%])")
    assert(prefix, "unexpected dialogue format")
    local payload = prefix .. "#Speed[0]" .. it.raw
    if #payload > 980 then payload = payload:sub(1, 980) end
    pcsx2.write_bytes(a1, payload .. "\0")
    active = true
    wait_frames = (idx == 1) and 35 or settle
    L.log(string.format("TEXT %s f%d %s", it.id, L.frame, it.hex))
  end
end)

L.on_frame(function(n)
  -- If resuming from ev_dialogue savestate (already inside OP 0xCD state 0x64), re-trigger 0x0A once
  if STATE_IN and n == 3 and idx == 0 and thread_ptr then
    pcsx2.write16(thread_ptr + 0x2EE, 0x0A)
  end
  if active then
    wait_frames = wait_frames - 1
    if wait_frames == 0 then
      local safe_id = items[idx].id:gsub("[^%w_%-]", "_")
      L.shot(string.format("v%04d_%s.png", idx, safe_id))
      L.log(string.format("VIEWER_SHOT %d/%d %s f%d", idx, #items, items[idx].id, n))
      if idx >= #items then
        active = false
        L.stop()
      elseif thread_ptr then
        active = false
        -- Rewind OP 0x00CD state back to 0x0A (SetText) without advancing script_pc
        pcsx2.write16(thread_ptr + 0x2EE, 0x0A)
      end
    end
  end
end)
