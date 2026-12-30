-- Show given strings in the game's own menu windows: on a real screen, replace what a window draws.
-- Run through tools/menu_view.py, from a savestate of the screen.
--   SWAP_FILE  lines "step<TAB>window<TAB>hex bytes"; a window is the name the game gives it (first argument of 0x2032D0)
--   ENTER      route played first, "20 -;4 triangle;90 -"
--   KEYS       routes played in turn to make the screen draw again, separated by "|": "4 down;10 -|4 up;10 -"
--   SETTLE     frames between the route and the shot (default 14)
-- Shots: s<step>.png. Log: SHOWN <step> <window>, and the text itself in the format of textlog.lua.
local BUFFER, ROOM = 0x01992000, 0x600      -- free end of the build's second segment (limit 0x01995000)
local steps, order, slots = {}, {}, {}
for line in assert(io.open(SWAP_FILE, "rb")):lines() do
  local n, window, hex = line:match("^(%d+)\t([^\t]+)\t(%x+)")
  n = tonumber(n)
  if not steps[n] then steps[n] = {}; order[#order + 1] = n end
  steps[n][window] = (hex:gsub("%x%x", function(b) return string.char(tonumber(b, 16)) end)) .. "\0"
  if not slots[window] then
    slots[window] = BUFFER
    BUFFER = BUFFER + ROOM
    assert(BUFFER <= 0x01995000, "too many windows")
  end
  assert(#steps[n][window] <= ROOM, "text too long")
end

local at, shown, idle, waiting, turn = 0, {}, 0, false, 0
local keys = {}
for part in (KEYS .. "|"):gmatch("(.-)|") do keys[#keys + 1] = part end

local function play(route)
  for frames, spec in route:gmatch("(%d+) ([^;]+)") do L.press(spec, tonumber(frames)) end
end

L.on_exec(0x002032D0, function()
  local name = pcsx2.read_bytes(pcsx2.get_reg("a0") & 0x1FFFFFF, 32)
  name = name:sub(1, (name:find("\0", 1, true) or 33) - 1)
  local text = steps[order[at]] and steps[order[at]][name]
  if not text then return end
  pcsx2.write_bytes(slots[name], text)
  pcsx2.set_reg("a1", slots[name])
  if not shown[name] then
    shown[name] = true
    L.log(string.format("SHOWN %d %s", order[at], name))
    L.log(string.format("DRAW 000000 000000 f%d %s", L.frame, (text:sub(1, -2):gsub(".", function(c)
      return string.format("%02X", c:byte())
    end))))
  end
end)

local function next_step()
  at, shown, idle, waiting = at + 1, {}, 0, true
  if at > #order then L.stop(); return end
  turn = turn % #keys + 1
  play(keys[turn])
end

L.on_frame(function(n)
  if n == 2 then play(ENTER or "4 -") end
  if n < 4 or not L.route_done() then return end
  idle = idle + 1
  if at == 0 then
    next_step()
  elseif waiting and idle >= (SETTLE or 14) then
    for name in pairs(steps[order[at]]) do
      if not shown[name] then
        if idle < 90 then return end
        L.shot(string.format("miss_%d.png", order[at]))
        error(string.format("step %d: window %s was not drawn", order[at], name), 0)
      end
    end
    L.shot(string.format("s%04d.png", order[at]))
    next_step()
  end
end)
