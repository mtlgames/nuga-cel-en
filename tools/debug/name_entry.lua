-- Plays PLAN on the name entry and checks RAM on the way. Driven by tools/name_check.py.
--
-- PLAN: steps separated by spaces.
--   circle, down*6     press (6 frames, then 18 frames of rest), n times
--   w60                wait 60 frames
--   page=2             the open page must be: 0 kana, 1 variants, 2 letters, 3 digits
--   cell=60            the chosen cell must be, on pages 1 to 3
--   name=82818282      hex of the start of the typed name must be (1983F50, two bytes per place)
--   shot=x             screenshot x.png
--   names              log the typed name: "NAMES surname|given"
--   map                the next main script becomes the world map; goes on when its menu is up
-- Every text that shows the hero's whole name is logged as "HERO <site> <text>".
-- Ends with "PLAN_OK" or "PLAN_FAIL <step> <found>".

local PAGE, CELL, NAME = 0x01983F7C, 0x01983F80, 0x01983F50
local SAVEDATA, MAP_STATE, MAP_READY = 0x00393AB0, 0x00394218, 0x00217EC0
local steps, at, wait, warp, waiting_map, done = {}, 1, 10, false, false, false

for step in PLAN:gmatch("%S+") do
  local key, count = step:match("^(%l%w*)%*(%d+)$")
  for _ = 1, tonumber(count or 1) do steps[#steps + 1] = key or step end
end

local function text(addr, size)
  local raw = pcsx2.read_bytes(addr, size or 256)
  return raw:sub(1, (raw:find("\0", 1, true) or #raw + 1) - 1)
end

local seen = {}
local function hero(site, addr)
  local line = "HERO " .. site .. " " .. text(addr)
  if not seen[line] then L.log(line) end
  seen[line] = true
end

L.on_exec(0x0021D1EC, function() hero("confirm", 0x01983E30) end)
L.on_exec(0x00131C38, function() hero("slot", pcsx2.get_reg("sp") + 0x40) end)
L.on_exec(0x00230EEC, function() hero("ruler", pcsx2.get_reg("sp") + 0x70) end)
L.on_exec(0x0012771C, function()
  if warp then
    local sd = pcsx2.read32(SAVEDATA)
    pcsx2.write32(sd + 0x10F1C, 1)
    pcsx2.write32(sd + 0x10F20, 503)
    warp = false
  end
end)

local function finish(line)
  if not done then L.log(line) end
  done = true
  L.stop()
end

L.on_frame(function()
  if done then return end
  if waiting_map then
    if pcsx2.read32(MAP_STATE) ~= MAP_READY then return end
    waiting_map, wait = false, 30
  end
  wait = wait - 1
  if wait > 0 then return end
  local step = steps[at]
  if not step then return finish("PLAN_OK") end
  at = at + 1
  wait = 1
  local key, value = step:match("^(%l+)=(%w+)$")
  if key == "shot" then
    L.shot(value .. ".png")
    wait = 2
  elseif key then
    local found
    if key == "name" then
      found = pcsx2.read_bytes(NAME, #value // 2):gsub(".", function(c) return ("%02X"):format(c:byte()) end)
    else
      found = tostring(pcsx2.read16(key == "page" and PAGE or CELL))
    end
    if found ~= value then finish(("PLAN_FAIL %d %s found %s"):format(at - 1, step, found)) end
  elseif step:match("^w%d+$") then
    wait = tonumber(step:sub(2))
  elseif step == "names" then
    L.log("NAMES " .. text(NAME, 6) .. "|" .. text(NAME + 6, 6))
  elseif step == "map" then
    warp, waiting_map = true, true
  else
    L.press(step, 6)
    wait = 24
  end
end)
