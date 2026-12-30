-- NUGA-CEL! (SLPM-55193) Debug Warp script for Phase 2 / 5 / 8 QA.
-- Cold boots and lands on any scene, menu, submenu, shop, battle, dungeon, event or ending by name.
--
-- Usage:
--   python -X utf8 tools/skill.py emu.py "rom/Nuga-Cel!.iso" --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='world_map'" --frames 1200 --smoke
--   python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom "rom/Nuga-Cel!.iso" --warp tools/debug/warp.lua --out work/states --jobs 4
--
-- Options (--var NAME=1):
--   GOD=1   pin ally battle HP to max + keep party HP full & fatigue 0 in g_SaveData
--   NOENC=1 suppress random dungeon encounters (OP 0x00E8)
--   FAST=1  instant dialogue text (#Speed[0]), 999999G, Lv99/999 stats, 0 fatigue
--
-- scene_states.py passes SCENE_FLAG and SCENE_VAL: this logs "SCENE_OK <scene>" / "SCENE_FAIL <scene>"
-- whenever the check flips, and the last mark must be SCENE_OK.

local function peek(a, width)
  if width == 4 then return pcsx2.read32(a) end
  if width == 2 then return pcsx2.read16(a) end
  return pcsx2.read8(a)
end

local function check_flag(addr, val)
  if val > 0xFFFF then return pcsx2.read32(addr) == val
  elseif val > 0xFF then return pcsx2.read16(addr) == val
  else return pcsx2.read8(addr) == val end
end

local function set_flag_bit(sd, fid)
  local off = sd + 0x11F10 + math.floor(fid / 32) * 4
  local cur = pcsx2.read32(off)
  local bit = 1 << (fid % 32)
  pcsx2.write32(off, cur | bit)
end

local function prep_rich_save(sd)
  pcsx2.write32(sd + 0x10, 999999)
  pcsx2.write32(sd + 0x50, 999999)
  -- Populate owned items 1..40 so heal/shop/synth lists are non-empty
  for i = 0, 39 do pcsx2.write32(sd + 0xD0B4 + i * 4, i + 1) end
  pcsx2.write32(sd + 0xE050, 40)
  -- Mark synthesis tutorial (0x445C) already seen so synth menus open directly
  set_flag_bit(sd, 0x445C)
end

local function prep_gallery(sd)
  for fid = 0x4330, 0x447F do set_flag_bit(sd, fid) end
end

local function queue_steps(steps)
  for _, st in ipairs(steps) do
    L.press(st[2], st[1])
  end
end

-- PROJECT 1: Safe screen addresses (verified from SLPM_551.93 disassembly)
local G_SAVEDATA_PTR = 0x00393AB0  -- -> 0x003B1C80
local MAIN_STATE     = 0x00393500  -- 0x208 = MainScript running
local WMAP_STATE_FN  = 0x00394218  -- 0x00217EC0 = World Map main menu idle
-- 0x2442A0 returns the dynamically allocated battle context. Growing SD moves it.
local function battle_actors()
  local ctx = pcsx2.read32(0x394254)
  if ctx >= 0x100000 and ctx < 0x1FF0000 then return ctx + 0x2510 end
end

-- PROJECT 2: Scene definitions
--   slot, id:   MainScript (uni_slot, uni_id) poked at 0x0012771C before load
--   vars:       script global var[k] = v (g_SaveData + 0x10F10 + k*4)
--   rich:       populate 999999G + 40 items
--   gallery:    unlock all gallery flags
--   wait_addr/wait_val: RAM condition to wait for before queuing `steps`
--   steps:      { {frames, buttons}, ... } queued via L.press once wait condition holds
--   one_hit:    force enemy battle HP to 1 and ally ATK to 999 to reach battle victory result
local SCENES = {
  -- Boot, Title, System Entry Screens
  fiction        = { slot = 1, id = 500, wait_addr = MAIN_STATE, wait_val = 0x208,
                     steps = { {280, "-"}, {6, "start"}, {160, "-"}, {6, "start"} } },
  title          = { slot = 1, id = 501 },
  name_entry     = { slot = 1, id = 501, wait_addr = MAIN_STATE, wait_val = 0x208,
                     steps = { {220, "-"}, {6, "left"}, {30, "-"}, {6, "circle"}, {150, "-"}, {6, "circle"} } },
  load_menu      = { slot = 1, id = 501, wait_addr = MAIN_STATE, wait_val = 0x208,
                     steps = { {220, "-"}, {6, "circle"} } },
  gallery        = { slot = 1, id = 501, gallery = true, wait_addr = MAIN_STATE, wait_val = 0x208,
                     steps = { {220, "-"}, {6, "right"}, {30, "-"}, {6, "circle"} } },
  debug_menu     = { slot = 1, id = 1 },

  -- World Map & Every Submenu (waits for WMAP_STATE_FN == 0x00217EC0)
  world_map      = { slot = 1, id = 503, rich = true },
  map_move       = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "circle"}, {90, "-"}, {6, "circle"} } },
  shop_menu      = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "down"}, {24, "-"}, {6, "circle"} } },
  shop_buy       = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "down"}, {24, "-"}, {6, "circle"}, {210, "-"}, {6, "circle"} } },
  shop_tryon     = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "down"}, {24, "-"}, {6, "circle"}, {210, "-"}, {6, "down"}, {24, "-"}, {6, "circle"} } },
  shop_sell      = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "down"}, {24, "-"}, {6, "circle"}, {210, "-"}, {6, "down"}, {24, "-"}, {6, "down"}, {24, "-"}, {6, "circle"} } },
  synth_costume  = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "down"}, {24, "-"}, {6, "circle"}, {210, "-"},
                               {6, "down"}, {20, "-"}, {6, "down"}, {20, "-"}, {6, "down"}, {24, "-"}, {6, "circle"},
                               {180, "-"}, {6, "circle"} } },
  synth_item     = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "down"}, {24, "-"}, {6, "circle"}, {210, "-"},
                               {6, "down"}, {20, "-"}, {6, "down"}, {20, "-"}, {6, "down"}, {24, "-"}, {6, "circle"},
                               {180, "-"}, {6, "down"}, {24, "-"}, {6, "circle"} } },
  party_status   = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "right"}, {24, "-"}, {6, "circle"}, {60, "-"}, {6, "circle"}, {150, "-"}, {6, "circle"} } },
  party_equip    = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "right"}, {24, "-"}, {6, "circle"}, {60, "-"}, {6, "right"}, {24, "-"}, {6, "circle"}, {150, "-"}, {6, "circle"} } },
  party_recruit  = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "right"}, {24, "-"}, {6, "circle"}, {60, "-"}, {6, "down"}, {24, "-"}, {6, "circle"} } },
  party_dismiss  = { slot = 1, id = 503, rich = true, dismissible = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "right"}, {24, "-"}, {6, "circle"}, {60, "-"}, {6, "down"}, {24, "-"}, {6, "right"}, {24, "-"}, {6, "circle"} } },
  party_heal     = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "right"}, {24, "-"}, {6, "circle"}, {60, "-"}, {6, "down"}, {24, "-"}, {6, "down"}, {24, "-"}, {6, "circle"} } },
  info_menu      = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "down"}, {24, "-"}, {6, "right"}, {24, "-"}, {6, "circle"} } },
  system_options = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "down"}, {24, "-"}, {6, "down"}, {24, "-"}, {6, "circle"}, {60, "-"}, {6, "down"}, {24, "-"}, {6, "circle"} } },
  system_save    = { slot = 1, id = 503, rich = true, wait_addr = WMAP_STATE_FN, wait_val = 0x00217EC0,
                     steps = { {20, "-"}, {6, "down"}, {24, "-"}, {6, "down"}, {24, "-"}, {6, "circle"}, {60, "-"}, {6, "circle"} } },

  -- Formation, Battle, Battle Skills, Battle Victory Result, Dungeon
  formation      = { slot = 1, id = 1, wait_addr = MAIN_STATE, wait_val = 0x208,
                     steps = { {120, "-"}, {6, "down"}, {16, "-"}, {6, "down"}, {16, "-"}, {6, "down"}, {16, "-"}, {6, "down"}, {16, "-"}, {6, "down"}, {20, "-"}, {6, "circle"} } },
  battle         = { slot = 1, id = 551, vars = { [22] = 1, [50] = 1, [51] = 1, [52] = 1, [53] = 5 } },
  battle_skill   = { slot = 1, id = 551, vars = { [22] = 1, [50] = 1, [51] = 1, [52] = 1, [53] = 5 },
                     wait_addr = MAIN_STATE, wait_val = 0x208,
                     steps = { {560, "-"}, {6, "down"}, {24, "-"}, {6, "circle"} } },
  battle_result  = { slot = 1, id = 551, vars = { [22] = 1, [50] = 1, [51] = 1, [52] = 1, [53] = 5 },
                     one_hit = true, mash_battle = true },
  dungeon        = { slot = 1, id = 552, vars = { [6] = 1, [22] = 1, [25] = 0 },   -- 6: the ward (1 Minato), whose dungeon opens
                     wait_addr = MAIN_STATE, wait_val = 0x208,
                     steps = { {360, "-"}, {6, "circle"}, {180, "-"}, {6, "triangle"} } },

  -- Story Events, Dialogue, Choices, Tutorials, Endings & Game Over
  ev_prologue    = { slot = 5, id = 1, wait_addr = MAIN_STATE, wait_val = 0x208,
                     steps = { {300, "-"}, {6, "start"}, {120, "-"} } },
  ev_tutorial    = { slot = 5, id = 2 },
  ev_dialogue    = { slot = 5, id = 3 },
  ev_choice      = { slot = 5, id = 80, wait_addr = MAIN_STATE, wait_val = 0x208,
                     steps = { {460, "-"}, {6, "circle"} } },
  ev_synth_tut   = { slot = 1, id = 599 },
  ev_ending_good = { slot = 5, id = 66 },
  ev_ending_bad  = { slot = 5, id = 64 },
  gameover_light = { slot = 1, id = 553, vars = { [10] = 0 } },
  gameover_dark  = { slot = 1, id = 553, vars = { [10] = 1 } },
}

-- PROJECT 3 & 4: Opt-in cheats applied every frame + instant text hook when FAST=1
local function apply_cheats(sc, actors)
  local sd = pcsx2.read32(G_SAVEDATA_PTR)
  if sd == 0 then return end
  if GOD then
    -- Keep party HP full and fatigue 0 in g_SaveData
    for i = 0, 4 do
      local ch = sd + 0x64 + i * 0x124
      local mhp = pcsx2.read32(ch + 0xC8)
      if mhp > 0 and mhp < 10000 then
        pcsx2.write32(ch + 0xC4, mhp)
        pcsx2.write32(ch + 0x118, 0)
      end
    end
    -- Keep active battle allies (slots 0..2) at max HP
    if not actors then return end
    for i = 0, 2 do
      local act = actors + i * 0x540
      local mhp = pcsx2.read32(act + 0xC8)
      if mhp > 0 and mhp < 10000 then
        pcsx2.write32(act + 0xC4, mhp)
      end
    end
  end
  if FAST then
    pcsx2.write32(sd + 0x10, 999999)
    pcsx2.write32(sd + 0x50, 999999)
    for i = 0, 4 do
      local ch = sd + 0x64 + i * 0x124
      if pcsx2.read32(ch) ~= 0 then
        pcsx2.write32(ch + 0xBC, 99)
        pcsx2.write32(ch + 0xC4, 999)
        pcsx2.write32(ch + 0xC8, 999)
        for s = 0, 4 do pcsx2.write32(ch + 0xD4 + s * 4, 999) end
        pcsx2.write32(ch + 0x118, 0)
      end
    end
  end
  if actors and sc and sc.one_hit then
    -- Lower enemies (slots 3..5) to 1 HP and buff allies ATK so battle ends cleanly in 1 round
    for i = 0, 2 do
      local act = actors + i * 0x540
      if pcsx2.read32(act + 0xC8) > 0 then
        pcsx2.write32(act + 0xC4, pcsx2.read32(act + 0xC8))
        pcsx2.write32(act + 0xD4, 999)
      end
    end
    for i = 3, 5 do
      local act = actors + i * 0x540
      local cur = pcsx2.read32(act + 0xC4)
      if cur > 1 and cur < 10000 then
        pcsx2.write32(act + 0xC4, 1)
      end
    end
  end
end

if FAST then
  -- Instant dialogue text without triggering auto-skip mode
  L.on_exec(0x001CCD44, function()
    local a1 = pcsx2.get_reg("a1")
    local cur = pcsx2.read_bytes(a1, 512)
    local z = cur:find("\0", 1, true)
    if z then cur = cur:sub(1, z - 1) end
    if not cur:match("^#Speed%[0%]") then
      pcsx2.write_bytes(a1, "#Speed[0]" .. cur .. "\0")
    end
  end)
end

if NOENC then
  -- In OP 0x00E8 (dungeon), prevent random battle return code 3 by zeroing encounter trigger
  L.on_exec(0x00208440, function()
    local sd = pcsx2.read32(G_SAVEDATA_PTR)
    if sd ~= 0 then pcsx2.write32(sd + 0x10F10 + 52 * 4, 0) end
  end)
end

local warped = SCENE == nil or SCENE == ""  -- no SCENE: only cheats + flag check (--sav-cases)
local sc = nil
if not warped then
  sc = SCENES[SCENE]
  if not sc then error("warp.lua: no scene " .. tostring(SCENE)) end
end

if sc and sc.gallery then
  -- Skip the Gallery's memory-card load check so cold boots open the 100%-unlocked Gallery directly
  L.on_exec(0x00213A04, function()
    pcsx2.set_reg("v0", 1)
  end)
end

local queued = false

-- Boot hook: runs right before MainScript loads from g_SaveData+0x10F1C/0x10F20 (~frame 668)
L.on_exec(0x0012771C, function()
  if not warped and sc then
    local sd = pcsx2.read32(G_SAVEDATA_PTR)
    if sc.rich then prep_rich_save(sd) end
    if sc.gallery then prep_gallery(sd) end
    if sc.dismissible then
      local ch4 = sd + 0x64 + 4 * 0x124
      pcsx2.write32(ch4, pcsx2.read32(ch4) | 0x10)
    end
    if sc.vars then
      for k, v in pairs(sc.vars) do
        pcsx2.write32(sd + 0x10F10 + k * 4, v)
      end
    end
    pcsx2.write32(sd + 0x10F1C, sc.slot)
    pcsx2.write32(sd + 0x10F20, sc.id)
    warped = true
    L.log(string.format("WARP %s slot=%d id=%d frame %d", SCENE, sc.slot, sc.id, L.frame))
  end
end)

local last
L.on_frame(function(n)
  local actors = battle_actors()
  apply_cheats(sc, actors)
  if actors and warped and sc and sc.mash_battle and n >= 1200 then
    -- Press circle periodically while any enemy still has HP > 0; stop once victory triggers
    local alive = false
    for i = 3, 5 do
      if pcsx2.read32(actors + i * 0x540 + 0xC4) > 0 then alive = true end
    end
    if alive and L.route_done() and (n % 26 == 0) then
      L.press("circle", 6)
    end
  end
  if warped and sc and sc.steps and not queued then
    if not sc.wait_addr or check_flag(sc.wait_addr, sc.wait_val) then
      queue_steps(sc.steps)
      queued = true
      L.log(string.format("STEPS %s frame %d", SCENE, n))
    end
  end
  if SCENE_FLAG then
    local ok = warped and check_flag(SCENE_FLAG, SCENE_VAL)
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
