-- Log every distinct texture cell the immediate-mode sprite code draws (docs/re/graphics.md, "Cells").
-- Run through tools/uvlog.py. Flush is 0x1AC730; *0x01538C8C points at the quad packet:
--   +0x20 TEX0, +0x50/+0x54 u/v of the first corner, +0xB0/+0xB4 of the opposite one, +0x70/+0x74 and +0xD0/+0xD4
--   their x/y (all 12.4).
-- Rows: CELL tex_entry u0 v0 u1 v1 x0 y0 x1 y1; TEX entry <48 bytes of the texture table row, name at +0x14>
local TABLE, ROWS = 0x018F8130, 1024
local seen, known = {}, {}
local r32 = pcsx2.read32

local function s32(a)
  local v = r32(a)
  return v >= 0x80000000 and v - 0x100000000 or v
end

local function entry(lo, hi)
  local key = lo .. ":" .. hi
  if known[key] == nil then
    known[key] = -1
    for i = 0, ROWS - 1 do
      local p = TABLE + i * 48
      if r32(p + 0x28) == lo and r32(p + 0x2C) == hi then
        known[key] = i
        local t = {}
        for o = 0, 44, 4 do t[#t + 1] = string.format("%08X", r32(p + o)) end
        L.log("TEX " .. i .. " " .. table.concat(t, " "))
        break
      end
    end
  end
  return known[key]
end

L.on_exec(0x001AC730, function()
  local q = r32(0x01538C8C)
  if q < 0x100000 or q >= 0x2000000 then return end
  local e = entry(r32(q + 0x20), r32(q + 0x24))
  local row = string.format("CELL %d %d %d %d %d %d %d %d %d", e,
    s32(q + 0x50) // 16, s32(q + 0x54) // 16, s32(q + 0xB0) // 16, s32(q + 0xB4) // 16,
    (s32(q + 0x70) - 0x6C00) // 16, (s32(q + 0x74) - 0x7200) // 16,
    (s32(q + 0xD0) - 0x6C00) // 16, (s32(q + 0xD4) - 0x7200) // 16)
  if not seen[row] then
    seen[row] = true
    L.log(row)
  end
end)
