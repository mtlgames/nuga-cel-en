-- Log every string the game hands to its text renderer (0x2032D0), once per caller, script instruction and text.
--   SCRIPT <archive slot> <member> <address of its STCM2L header>
--   DRAW <caller> <offset of the running script instruction> f<frame> <hex bytes>
--   WINDOW <caller> <name of the window it draws in> f<frame of the first time>
-- tools/textcov.py turns these lines into the ids of script/*.json.
local seen, base, script = {}, 0, nil
TEXT_FN = {}   -- other scripts may add functions(text, caller, offset), called for every draw

local function offset(ins)
  if ins < 0x100000 or ins >= 0x2000000 then return 0 end
  local id = pcsx2.read32(0x003C2B94) .. " " .. pcsx2.read32(0x003C2B98)
  if id ~= script or ins < base then
    base = 0
    for p = ins & ~15, math.max(0x100000, (ins & ~15) - 0x40000), -16 do
      if pcsx2.read32(p) == 0x4D435453 and pcsx2.read16(p + 4) == 0x4C32 then base = p; break end
    end
    if base == 0 then return 0 end
    script = id
    L.log(string.format("SCRIPT %s %08X", id, base))
  end
  return ins - base
end

-- Address of the running script; with the address of one of its instructions, also before its first text.
function TEXT_BASE(ins)
  if ins then offset(ins & 0x1FFFFFF) end
  return base
end

L.on_exec(0x002032D0, function()
  local p = pcsx2.get_reg("a1") & 0x1FFFFFF
  if p < 0x100000 then return end
  local s = pcsx2.read_bytes(p, 4096)       -- a kanji page of the name entry has 1,200 bytes and more
  local z = s:find("\0", 1, true)
  if z then s = s:sub(1, z - 1) end
  if s == "" then return end
  local ra = pcsx2.get_reg("ra") - 8
  local off = offset(pcsx2.read32(0x0039360C) & 0x1FFFFFF)
  for _, fn in ipairs(TEXT_FN) do fn(s, ra, off) end
  local key = ra .. ":" .. off .. ":" .. s
  if seen[key] then return end
  seen[key] = true
  local w = pcsx2.read_bytes(pcsx2.get_reg("a0") & 0x1FFFFFF, 32)
  w = ra .. " " .. w:sub(1, (w:find("\0", 1, true) or 33) - 1)
  if not seen[w] then
    seen[w] = true
    L.log(string.format("WINDOW %06X %s f%d", ra, w:match(" (.*)"), L.frame))
  end
  L.log(string.format("DRAW %06X %06X f%d %s", ra, off, L.frame, (s:gsub(".", function(c)
    return string.format("%02X", c:byte())
  end))))
end)
