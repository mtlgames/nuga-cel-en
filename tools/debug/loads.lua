-- Log what the game reads from its archives, and hand it other entries of the same kind.
--   A request is 0x189D10(asynchronous, archive number, entry number, ..); every lookup of an entry in an archive's
--   table goes through 0x189BF0(archive, entry), from there and from a few direct readers.
--   log: "LOAD archive entry fFRAME", "GIVE archive entry>other"
--   GIVE  "3:3601-3628" the requests of archive 3 for one of these entries get 3601, 3602, .. in turn, one step per
--         shot of tools/debug/flow.lua, so all reads of one screen get the same entry; "3:3001-3899=3203,3301" they get
--         the entries of that list; several with ";" between them
local give = {}
for archive, from, to, list in (GIVE or ""):gmatch("(%d+):(%d+)%-(%d+)=?([%d,]*)") do
  local g = { archive = tonumber(archive), from = tonumber(from), to = tonumber(to), at = 0, list = {} }
  for n in list:gmatch("%d+") do g.list[#g.list + 1] = tonumber(n) end
  if #g.list == 0 then
    for n = g.from, g.to do g.list[#g.list + 1] = n end
  end
  give[#give + 1] = g
end
local frame = 0
L.on_frame(function(n) frame = n end)

function next_entry()
  for _, g in ipairs(give) do g.at = g.at + 1 end
end

L.on_exec(0x00189D10, function()
  local archive, entry = pcsx2.get_reg("a1") & 0xFFFFFFFF, pcsx2.get_reg("a2") & 0xFFFFFFFF
  for _, g in ipairs(give) do
    if archive == g.archive and entry >= g.from and entry <= g.to then
      local other = g.list[1 + g.at % #g.list]
      L.log(string.format("GIVE %d %d>%d f%d", archive, entry, other, frame))
      pcsx2.set_reg("a2", other)
    end
  end
end)

L.on_exec(0x00189BF0, function()
  L.log(string.format("LOAD %d %d f%d", pcsx2.get_reg("a0") & 0xFFFFFFFF, pcsx2.get_reg("a1") & 0xFFFFFFFF, frame))
end)
