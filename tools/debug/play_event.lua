-- Play one script of 05_EVENT.UNI (or 01_MINKU.UNI) from a cold boot, shoot every text box and answer every choice.
-- Run through tools/tour.py, together with textlog.lua (which must come first).
--   EVENT   archive member to play          SLOT  5 = 05_EVENT (default), 1 = 01_MINKU
--   PICK    option taken at each choice (0 = first); a choice met again takes the next one
--   SETTLE  frames between a new text and its shot (default 40: at 26 a girl was still walking in, with no bubble yet)
--   SCRIPT_VARS  "k=v,k=v" script variables set before the start
--   JUMPS   "start:line,.." script offsets: after each text the script goes on at the next `start` whose `line` was
--           not shown yet. For lines that need a flag, a relationship or an earlier choice.
--   JUMP_FROM  no jump before this script offset, for a script that begins on a dark screen
-- Shots: t<script offset>_<n>.png, n counts the texts one instruction draws. Log: SHOT <offset> <file>, and
-- ENDED when the script is over, STUCK or LOOP when it goes nowhere.
local slot, settle = SLOT or 5, SETTLE or 40
local booted, started = false, 0
local due, quiet, menu = nil, 0, nil
local visits, count = {}, {}
local current, last_ins
local drawn, fighting = {}, false
local jumps, armed, over = nil, ARMED or false, false     -- ARMED=true: jump at the first instruction
-- The formation screen ahead of a fight, by the code that writes its prompt: put one girl in, then set out.
local FORMATION = { [0x20CC14] = "place", [0x20D2E4] = "circle", [0x20D9A4] = "add", [0x20E53C] = "yes" }
local keys, placed, talked = nil, false, false

if JUMPS then
  jumps = {}
  for a, b in JUMPS:gmatch("(%d+):(%d+)") do jumps[#jumps + 1] = { tonumber(a), tonumber(b) } end
end

L.on_exec(0x0012771C, function()
  if booted then return end
  booted = true
  local sd = pcsx2.read32(0x00393AB0)
  for k, v in (SCRIPT_VARS or ""):gmatch("(%d+)=(%-?%d+)") do
    pcsx2.write32(sd + 0x10F10 + tonumber(k) * 4, tonumber(v) & 0xFFFFFFFF)
  end
  pcsx2.write_bytes(sd + 0x40, "Makino\0\0Chief\0\0\0")     -- the hero's name, for the lines that say it
  pcsx2.write32(sd + 0x10F1C, slot)
  pcsx2.write32(sd + 0x10F20, EVENT)
end)

-- Typed text appears at once: every speed command becomes zero, in place and at the same length.
L.on_exec(0x002032D0, function()
  local p = pcsx2.get_reg("a1") & 0x1FFFFFF
  if p < 0x100000 then return end
  local s, from = pcsx2.read_bytes(p, 512), 1
  s = s:sub(1, (s:find("\0", 1, true) or 513) - 1)
  while true do
    local a, b = s:find("#Speed%[[%d%.]+%]", from)
    if not a then return end
    pcsx2.write_bytes(p + a + 6, string.rep("0", b - a - 7))
    from = b + 1
  end
end)

TEXT_FN[#TEXT_FN + 1] = function(s, ra, ins)
  if ra == 0x1C9B60 then return end          -- the name tag comes with its line
  if ra == 0x1CCD44 then talked = true end   -- a character has opened the dialogue window
  local key = ra .. ":" .. ins .. ":" .. s
  local before = drawn[key]
  drawn[key] = L.frame
  if fighting or before and L.frame - before < 4 then return end   -- a menu that draws its text every frame
  current, due, quiet = ins, L.frame + settle, 0
  if FORMATION[ra] then keys = FORMATION[ra] end
  if ra == 0x1D3CE0 and pcsx2.read32(TEXT_BASE() + ins + 4) == 0xD4 then
    local _, n = s:gsub("#Color%[0%]", "")
    if last_ins ~= ins or not menu then
      visits[ins] = (visits[ins] or -1) + 1
      menu = { n = n, pick = ((PICK or 0) + visits[ins]) % math.max(n, 1) }
      L.log(string.format("CHOICE %08X %d of %d", ins, menu.pick, n))
    end
  end
  last_ins = ins
end

-- The interpreter's loop: a1 = thread, +4 the next instruction, +2CC and +2CE zero when it has not begun.
if jumps then
  L.on_exec(0x0018F5BC, function()
    if not armed or fighting then return end
    local t = pcsx2.get_reg("a1") & 0x1FFFFFF
    if pcsx2.read32(t + 0x2CC) ~= 0 then return end
    if pcsx2.read32(0x003C2B94) ~= slot or pcsx2.read32(0x003C2B98) ~= EVENT then return end
    local base = TEXT_BASE(pcsx2.read32(t + 4))
    if base == 0 then return end
    local off = (pcsx2.read32(t + 4) & 0x1FFFFFF) - base
    if off < 0 or off > 0x40000 or off == current then return end
    armed = false
    while #jumps > 0 and count[jumps[1][2]] do table.remove(jumps, 1) end
    if #jumps == 0 then over = true; return end
    local to = table.remove(jumps, 1)
    pcsx2.write32(t + 4, base + to[1])
    L.log(string.format("JUMP %06X", to[1]))
  end)
end

-- Win any fight the script starts: enemies at 1 HP, allies full and strong.
local function cheat()
  local ctx = pcsx2.read32(0x394254)
  fighting = ctx >= 0x100000 and ctx < 0x1FF0000
  if not fighting then return end
  if L.frame % 26 == 0 then L.press("circle", 5) end
  if L.frame % 400 == 0 then L.shot(string.format("fight_%05d.png", L.frame)) end
  quiet = 0
  for i = 0, 5 do
    local a = ctx + 0x2510 + i * 0x540
    local hp, top = pcsx2.read32(a + 0xC4), pcsx2.read32(a + 0xC8)
    if top > 0 and top < 10000 and hp > 0 and hp < 10000 then
      if i < 3 then
        pcsx2.write32(a + 0xC8, 999)       -- one blow of a boss is more than a new girl's own HP
        pcsx2.write32(a + 0xC4, 999)
        pcsx2.write32(a + 0xD4, 999)
        pcsx2.write32(a + 0xE4, 999)       -- speed: a fast boss dodged every blow
        if pcsx2.read32(a + 0x17C) > 0 then pcsx2.write32(a + 0x17C, 999) end     -- HP during the fight
      else
        pcsx2.write32(a + 0xC4, 1)
        if pcsx2.read32(a + 0x17C) > 1 then pcsx2.write32(a + 0x17C, 1) end
      end
    end
  end
end

local function finish(why)
  L.log(why .. " frame " .. L.frame)
  L.stop()
end

L.on_frame(function(n)
  if not booted then return end
  cheat()
  local s, id = pcsx2.read32(0x003C2B94), pcsx2.read32(0x003C2B98)
  if started == 0 then
    if s == slot and id == EVENT then started = n end
    return
  end
  if s ~= slot or id ~= EVENT then return finish(string.format("ENDED %d %d", s, id)) end
  if over then return finish("ENDED jumps") end
  if due and n >= due then
    due = nil
    count[current] = (count[current] or 0) + 1
    if count[current] <= 3 then
      local name = string.format("t%08X_%d.png", current, count[current])
      L.shot(name)
      L.log(string.format("SHOT %08X %s f%d", current, name, n))
    elseif count[current] > 24 then
      L.shot(string.format("loop_%d.png", n))
      return finish("LOOP")
    end
    -- before the first dialogue a jump lands in a window not opened yet
    armed = (talked or n - started > 3000) and current >= (JUMP_FROM or 0)
    if menu then
      for _ = 1, menu.pick do L.press("down", 4); L.press("-", 14) end
      menu = nil
    end
    if keys == "place" then
      keys = placed and "start" or "circle"
    elseif keys == "add" then
      keys, placed = "circle", true
    elseif keys == "yes" then
      L.press("left", 4)
      L.press("-", 14)
      keys = "circle"
    end
    L.press(keys or "circle", 4)
    keys = nil
    L.press("-", 6)
    return
  end
  if not due and L.route_done() then
    quiet = quiet + 1
    -- Late: scenes change for up to 400 frames between two lines, and a press just as the next line opened closed it
    -- before its shot. After that often: the way into a fight waits for the button.
    if quiet >= 420 and quiet % 16 == 0 then L.press("circle", 2) end
    if quiet == 600 or quiet == 1200 then L.press("start", 4) end   -- a movie
    local p = pcsx2.read32(0x0039360C) & 0x1FFFFFF
    if quiet > 900 and p > 0x100000 and pcsx2.read32(p) == 0 and pcsx2.read32(p + 4) == 0 then
      finish("ENDED return")               -- the script's last instruction: nothing was set to follow it
    elseif quiet > (QUIET or 1500) then
      L.shot(string.format("stuck_%d.png", n))
      finish("STUCK")
    end
  end
end)
