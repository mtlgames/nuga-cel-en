-- Open a ward panel of another kind than the one chosen on the map: 0x22C2D0(kind, ward).
--   PANEL  0 invest, 1 restore control, 2 build (no scene of the game was found that opens it), 3 demolish,
--          4 an army attacks one of our wards (back_window05 and enemy_name of 07_FUZZY)
L.on_exec(0x0022C2D0, function()
  L.log(string.format("PANEL kind %d ward %d", pcsx2.get_reg("a0") & 0xFFFF, pcsx2.get_reg("a1") & 0xFFFF))
  if PANEL then pcsx2.set_reg("a0", PANEL) end
end)
