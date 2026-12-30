-- Play a plan of presses and shots on a real screen (tools/flows.py), with tools/debug/textlog.lua logging the text.
--   PLAN  "20 -;4 circle;60 -;!menu;~400;!end": frames and buttons, "!name" a shot, "~N" circle every 24 frames for N
--         frames, "@N" wait for frame N without touching the pad, "?hex=hex" wait (at most 1200 frames) until the word at an address holds a value
--   POKE  "x+10=5;400000=1" words written every frame, addresses hex, values decimal: "s+" counts from the save
--         record, "b+" from the first fighter; "s+11F34/440=-1" writes 440 words in a row
--   ONCE  the same, written once at the first frame
local steps = {}
for token in PLAN:gmatch("[^;]+") do steps[#steps + 1] = token end
local at, mash, wait = 1, 0, 0

local function address(spec)
  local base, off = spec:match("^([sb])%+(%x+)$")
  if not base then return tonumber(spec, 16) end
  if base == "s" then
    local save = pcsx2.read32(0x00393AB0)       -- 0 early in a cold boot
    return save ~= 0 and save + tonumber(off, 16) or nil
  end
  local ctx = pcsx2.read32(0x394254)
  if ctx < 0x100000 or ctx >= 0x1FF0000 then return nil end
  return ctx + 0x2510 + tonumber(off, 16)
end

local function poke(list)
  for spec, words, value in (list or ""):gmatch("([%x+sb]+)/?(%d*)=(%-?%d+)") do
    local a = address(spec)
    for i = 0, a and (tonumber(words) or 1) - 1 or -1 do
      pcsx2.write32(a + 4*i, tonumber(value) & 0xFFFFFFFF)
    end
  end
end

L.on_frame(function(n)
  if n == 3 then poke(ONCE) end
  if n < 4 then return end
  poke(POKE)
  if mash > 0 then
    mash = mash - 1
    if mash % 24 == 0 then L.press("circle", 4) end
    return
  end
  while steps[at] do
    -- a frame to wait for, and the shot right after it, may fall between the presses of the warp script
    local free = steps[at]:match("^@") or steps[at]:match("^!") and (steps[at-1] or ""):match("^@")
    if not L.route_done() and not free then return end
    local token = steps[at]
    if token:sub(1, 1) == "!" then
      L.shot(token:sub(2) .. ".png")
      L.log("STEP " .. token .. " f" .. n)
      if next_entry then next_entry() end       -- tools/debug/loads.lua
    elseif token:sub(1, 1) == "~" then
      mash, at = tonumber(token:sub(2)), at + 1
      return
    elseif token:sub(1, 1) == "=" then      -- "=s+10D1C=3" written once, here
      poke(token:sub(2))
    elseif token:sub(1, 1) == "@" then     -- until frame N, leaving the pad to the warp script
      if n < tonumber(token:sub(2)) then return end
    elseif token:sub(1, 1) == "?" then
      local a, v = token:match("^%?(%x+)=(%x+)$")
      wait = wait + 1
      if pcsx2.read32(tonumber(a, 16)) ~= tonumber(v, 16) and wait < 1200 then return end
      L.log(string.format("STEP %s after %d frames", token, wait))
      wait = 0
    else
      local frames, spec = token:match("^(%d+) (%S+)$")
      assert(frames, "bad step " .. token)
      L.press(spec, tonumber(frames))
      at = at + 1
      return
    end
    at = at + 1
  end
  L.stop()
end)
