-- Play one of the disc's movies in place of the logo movie at boot, and shoot chosen movie frames.
-- Run through `tools/movies.py --shots`: MOVIE = 2..5, AT = {150, 320, ...} (29.97 per second).
-- Work area of the player: +4B last digit of the file name, +8 state (1E = playing), +5524 frame number.
local WORK = 0x01068F00
local due = 1

L.on_exec(0x0018AB54, function()       -- end of the function that takes the file name
  if pcsx2.read8(WORK + 0x4B) == 0x31 then
    pcsx2.write8(WORK + 0x4B, 0x30 + MOVIE)
    L.log("MOVIE " .. MOVIE)
  end
end)

L.on_frame(function()
  if not AT[due] or pcsx2.read32(WORK + 8) ~= 0x1E or pcsx2.read8(WORK + 0x4B) ~= 0x30 + MOVIE then return end
  local now = pcsx2.read32(WORK + 0x5524)
  if now >= AT[due] and now < 10000 then
    L.log(string.format("SHOT %d at %d", AT[due], now))
    L.shot(string.format("mov_%s_%05d.png", MOVIE, AT[due]))
    due = due + 1
  end
end)
