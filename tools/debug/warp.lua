-- Debug warp (tools/debug/warp.lua): from a cold boot, skip logos/FMV and launch any Kojin Kyouju scene directly
-- via live Smalltalk RAM patching (no --debugger required, no disc edits, survives KOJIN10.IM growth via OT lookup).
--   emu.py build/kojin_en.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='schedule'" --frames 1500 --sheet
--   options, each --var NAME=1: GOD (0 fatigue, healthy, max money/stats), NOENC (no illness), FAST (instant text/fades)
--   scene_states.py regen passes SCENE_FLAG/SCENE_VAL: logs "SCENE_OK <scene>" / "SCENE_FAIL <scene>" on flips.
--   For --sav-cases (SCENE nil/empty): leaves boot completely unmodified so Title -> Continue -> slot tests real loading.

local mem = PCSX.getMemPtr()

local function peek(a)
  return mem[a % 0x200000]
end
local function poke(a, v)
  mem[a % 0x200000] = v % 256
end
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o+1]*256 + mem[o+2]*65536 + mem[o+3]*16777216
end
local function w32(a, v)
  local o = a % 0x200000
  if v < 0 then v = v + 4294967296 end
  mem[o]   = v % 256
  mem[o+1] = math.floor(v / 256) % 256
  mem[o+2] = math.floor(v / 65536) % 256
  mem[o+3] = math.floor(v / 16777216) % 256
end
local function r16(a)
  local o = a % 0x200000
  return mem[o] + mem[o+1]*256
end

-- Smalltalk Object Table helpers (OT is fixed at 0x80010000; object bodies resolved dynamically)
local NIL_OOP   = 0x10008
local TRUE_OOP  = 0x10010
local FALSE_OOP = 0x10018

local function oop_of(idx)
  return 0x10000 + idx * 8
end
local function idx_of(oop)
  if (oop % 2) == 1 or oop < 0x10000 then return nil end
  local d = oop - 0x10000
  if (d % 8) ~= 0 then return nil end
  return math.floor(d / 8)
end
local function smallint(n)
  if n < 0 then n = n + 0x80000000 end
  return (n * 2) + 1
end
local function obj_ptr(idx)
  return r32(0x10000 + idx * 8)
end
local function obj_cls(idx)
  return r16(0x10000 + idx * 8 + 6)
end
local function obj_bytes(idx)
  local o = 0x10000 + idx * 8
  local val = r32(o)
  local b4 = mem[o + 4]
  local b5 = mem[o + 5]
  if b4 == 0 then return "" end
  if b4 == 1 then
    local n = 4 - (b5 % 4)
    local t = {}
    for i = 0, n - 1 do t[#t + 1] = string.char(mem[o + i]) end
    return table.concat(t)
  end
  local words = b4
  if b4 == 0xFF then words = r32(val - 4) end
  local n = words * 4 - (b5 % 4)
  if n < 0 then return "" end
  if n > 256 then n = 256 end
  local base = val % 0x200000
  local t = {}
  for i = 0, n - 1 do t[#t + 1] = string.char(mem[base + i]) end
  return table.concat(t)
end
local function assoc_get(idx)
  local p = obj_ptr(idx)
  if p < 0x10000 then return 0 end
  return r32(p + 4)
end
local function assoc_set(idx, oop)
  local p = obj_ptr(idx)
  if p >= 0x10000 then w32(p + 4, oop) end
end
local function slot_get(idx, slot)
  local p = obj_ptr(idx)
  if p < 0x10000 then return 0 end
  return r32(p + slot * 4)
end
local function slot_set(idx, slot, oop)
  local p = obj_ptr(idx)
  if p >= 0x10000 then w32(p + slot * 4, oop) end
end

-- Deterministic 16-bit FNV-1a hash of a string (for real Smalltalk String/Symbol flag checks)
local function fnv16(s)
  local h = 0x811C
  for i = 1, #s do
    local b = string.byte(s, i)
    -- XOR without bitwise op (Lua 5.1 safe)
    local r, bit = 0, 1
    local a, c = h, b
    while a > 0 or c > 0 do
      local ra, rc = a % 2, c % 2
      if ra ~= rc then r = r + bit end
      a = math.floor(a / 2)
      c = math.floor(c / 2)
      bit = bit * 2
    end
    h = (r * 0x0193) % 65536
  end
  return h
end

-- Real game-state flag reader:
-- If addr is in the Smalltalk Object Table (0x80010000..0x800230DF), dereference that Association's live value.
-- Otherwise read the raw PS1 RAM byte at addr.
local function read_flag(addr)
  local a = addr % 0x200000
  if a >= 0x10000 and a < 0x230E0 and ((a - 0x10000) % 8) == 0 then
    local idx = math.floor((a - 0x10000) / 8)
    local oop = assoc_get(idx)
    if oop == 0 or oop == NIL_OOP or oop == FALSE_OOP then return 0 end
    if oop == TRUE_OOP then return 1 end
    if (oop % 2) == 1 then
      return math.floor(oop / 2) % 65536
    end
    local vi = idx_of(oop)
    if not vi then return 0 end
    local cls = obj_cls(vi)
    if cls == 0x000A or cls == 0x017C then
      return fnv16(obj_bytes(vi))
    elseif cls == 0x0176 then
      -- Association (e.g. LastTextBlock = 'OH_11.T_' -> ByteArray): hash its key string
      local kp = obj_ptr(vi)
      local ki = idx_of(r32(kp))
      if ki then return fnv16(obj_bytes(ki)) end
      return 1
    end
    return 1
  end
  return peek(addr)
end

-- Key Smalltalk object indices (verified in KOJIN10.IM)
local ASSOC = {
  PsxSystem      = 6406,
  Player         = 5295,
  Haruka         = 5296,
  Nanako         = 5298,
  Yuuki          = 5299,
  Sae            = 5301,
  Remi           = 5302,
  Chihiro        = 5304,
  Yumiko         = 5305,
  Ayumi          = 5306,
  Screen         = 2550,
  Tutor          = 2545,
  DATE           = 2509,
  BLOCKNO        = 2511,
  TickWait       = 6436,
  Handshake      = 9015, -- #カウンタ (unused during boot; never touched by waitTicks:)
  TestEnable     = 6439,
  FadeOutInTicks = 6477,
  AddWaitTick    = 6501,
  NewGame        = 6916,
  LastBGNAME     = 6708,
  LastFG         = 6710,
  LastSEQ        = 6713,
  LastTextBlock  = 6720,
  ScheduleSG     = 6494,
  MsgWndParamNow = 6520,
  MessageWindow  = 6502,
  TitleWindow    = 6507,
  SelectedObj    = 5233, -- #選んだもの
  SelectedVal    = 5234, -- #選んだ値
  IsFirstSched   = 6915,
}
local OBJ = {
  Player  = 6336,
  Haruka  = 6416,
  Nanako  = 6423,
  Yuuki   = 6456,
  Sae     = 6480,
  Remi    = 6516,
  Chihiro = 6532,
  Yumiko  = 6571,
  Ayumi   = 6600,
}
local CLS = {
  Player  = 5118,
  Haruka  = 5509,
  Nanako  = 5527,
  Yuuki   = 5427,
  Sae     = 5453,
  Remi    = 5478,
  Chihiro = 5504,
  Yumiko  = 5556,
  Ayumi   = 5570,
}
local SYM = {
  waitTicks   = oop_of(2973), -- #waitTicks:
  BG          = oop_of(3084), -- #BG:
  HIDEMSG     = oop_of(3905), -- #HIDEMSG
  SHOWMSG     = oop_of(3925), -- #SHOWMSG
  clearAll    = oop_of(3101), -- #clearAll
  option      = oop_of(5284), -- #option
  Sadj        = oop_of(5287), -- #Sadj
  Omk         = oop_of(5290), -- #Omk:
  EvV         = oop_of(5294), -- #EvV:
  SdR         = oop_of(5297), -- #SdR:
  ScR         = oop_of(5303), -- #ScR:
  KrB         = oop_of(5300), -- #KrB:
  Agr         = oop_of(5307), -- #Agr:
  makePlayer  = oop_of(4708), -- #makePlayer
  prologue    = oop_of(4330), -- #プロローグ
  editSched   = oop_of(2787), -- #editSchedule
  showStatus  = oop_of(4021), -- #showStatus:start:end:
  shopping    = oop_of(3980), -- #shopping:with:with:
  karaoke     = oop_of(5349), -- #selectKaraoke:
  rentCar     = oop_of(4256), -- #車を借りる
  movieSel    = oop_of(4387), -- #映画選択:
  saveSelect  = oop_of(3960), -- #saveSelect
  saveSched   = oop_of(4027), -- #saveSchedule:with:
  loadSched   = oop_of(4006), -- #loadSchedule
  subjSel     = oop_of(4304), -- #教科選択画面
  ending      = oop_of(4249), -- #エンディング
  epilogue    = oop_of(4187), -- #epilogue
  result      = oop_of(5006), -- #結果
  dept        = oop_of(3886), -- #デパート
  street      = oop_of(3899), -- #ショッピング街
  conv        = oop_of(3909), -- #コンビニエンスストア
  at          = oop_of(34),   -- #at:
  convWith    = oop_of(2934), -- #conversation:with:
  perform     = oop_of(855),  -- #perform:
  monzen      = oop_of(4769), -- #門前? (verified below via 0x1a038 = idx 5127!)
  firstTutor  = 0x18C70,      -- #家庭教師初めて
  genkan      = 0x18FD8,      -- #玄関先での応対
  remiMeet    = 0x195A0,      -- #麗美・出現
  chihiroDog  = 0x18998,      -- #犬の散歩中
  gfBday      = 0x18648,      -- #プレイヤーの誕生日・基本
  shopChoice  = oop_of(2758), -- #買物:of:
  showInfo    = oop_of(5045), -- #showInfo
  setMsgWnd   = oop_of(3552), -- #setMsgWnd:
  fadeIn      = oop_of(3769), -- #fadeIn
  noFade      = oop_of(5339), -- #noFade
}
local STR = {
  empty    = oop_of(2507), -- ''
  KIHON_BG = oop_of(2538), -- 'KIHON_BG'
  CHR_MAK  = oop_of(2539), -- 'CHR_MAK'
  D_04A_1  = oop_of(6143), -- 'D_04A_1'
  MY_02_XB = oop_of(7100), -- 'MY_02_XB'
  STC_NEWB = oop_of(7493), -- 'STC_NEWB'
  LOGO_BEG = oop_of(7683), -- 'LOGO_BEG'
  D_09A_2  = oop_of(7703), -- 'D_09A_2'
  LAST_C   = oop_of(7733), -- 'LAST_C'
  D_05A_2  = oop_of(7750), -- 'D_05A_2'
}

-- Smalltalk bytecode builder for Method[9434] (28 literal slots, 113 bytecode bytes)
local function build_trampoline(emit_body)
  local lits = { oop_of(ASSOC.PsxSystem), oop_of(ASSOC.Handshake), SYM.waitTicks }
  local lit_map = {}
  for i, v in ipairs(lits) do lit_map[v] = i - 1 end
  local function add_lit(oop)
    if lit_map[oop] ~= nil then return lit_map[oop] end
    local idx = #lits
    assert(idx < 28, "warp.lua: >28 literals in trampoline")
    lits[idx + 1] = oop
    lit_map[oop] = idx
    return idx
  end
  local bc = {}
  local function b(...)
    for i = 1, select("#", ...) do bc[#bc + 1] = select(i, ...) end
  end
  local function push_int(n)
    if n == -1 then b(0x74)
    elseif n == 0 then b(0x75)
    elseif n == 1 then b(0x76)
    elseif n == 2 then b(0x77)
    elseif n >= -8192 and n <= 8191 then
      local v = n
      if v < 0 then v = v + 16384 end
      b(0x81, 0x80 + math.floor(v / 256), v % 256)
    else
      local idx = add_lit(smallint(n))
      b(0x80, 0x80 + idx)
    end
  end
  local function push_lit(oop)
    if oop == NIL_OOP then b(0x73)
    elseif oop == TRUE_OOP then b(0x71)
    elseif oop == FALSE_OOP then b(0x72)
    else
      local idx = add_lit(oop)
      if idx < 32 then b(0x20 + idx) else b(0x80, 0x80 + idx) end
    end
  end
  local function push_var(assoc_idx)
    local idx = add_lit(oop_of(assoc_idx))
    if idx < 32 then b(0x40 + idx) else b(0x80, 0xC0 + idx) end
  end
  local function send(sel_oop, nargs)
    local idx = add_lit(sel_oop)
    b(0x84, nargs, idx)
  end
  local function call_var(assoc_idx, sel_oop, args)
    push_var(assoc_idx)
    if args then
      for _, a in ipairs(args) do
        if type(a) == "table" then
          if a.var then push_var(a.var)
          elseif a.int then push_int(a.int)
          elseif a.lit then push_lit(a.lit) end
        else
          push_lit(a)
        end
      end
      send(sel_oop, #args)
    else
      send(sel_oop, 0)
    end
    b(0x87) -- pop
  end

  -- Handshake: TickWait := 1000; [TickWait == 1000] whileTrue: [PsxSystem waitTicks: 1]
  push_int(1000)
  b(0x82, 0xC1) -- extPopStore litVar 1 (TickWait)
  local wait_pc = #bc
  b(0x41) -- pushLitVar 1 (TickWait)
  push_int(1000)
  b(0xB6) -- arith =
  local jmpf_pos = #bc + 1
  b(0xAC, 0x00) -- patched below
  b(0x40, 0x76, 0x84, 0x01, 0x02, 0x87) -- PsxSystem waitTicks: 1; pop
  local back_delta = wait_pc - (#bc + 2)
  b(0xA4 + math.floor(back_delta / 256), back_delta % 256)
  bc[jmpf_pos + 1] = #bc - (jmpf_pos + 1)

  -- Scene body
  emit_body({
    b = b, push_int = push_int, push_lit = push_lit, push_var = push_var,
    send = send, call_var = call_var, add_lit = add_lit,
  })

  -- Infinite idle loop so returned scenes stay alive cleanly
  local idle_pc = #bc
  b(0x40) -- PsxSystem
  push_int(60)
  b(0x84, 0x01, 0x02, 0x87) -- waitTicks: 60; pop
  local idle_delta = idle_pc - (#bc + 2)
  b(0xA4 + math.floor(idle_delta / 256), idle_delta % 256)

  assert(#bc <= 113, "warp.lua: trampoline bytecode > 113 bytes (" .. #bc .. ")")
  return lits, bc
end

-- Helper state setups (applied after initSchedule + restart, right before scene call)
local PUPILS = { OBJ.Haruka, OBJ.Nanako, OBJ.Yuuki, OBJ.Sae, OBJ.Remi, OBJ.Chihiro }
local GIRLS  = { OBJ.Haruka, OBJ.Nanako, OBJ.Yuuki, OBJ.Sae, OBJ.Remi, OBJ.Chihiro, OBJ.Yumiko, OBJ.Ayumi }

local function setup_player_name()
  slot_set(OBJ.Player, 13, oop_of(7600)) -- default family name (Manabe)
  slot_set(OBJ.Player, 14, oop_of(7601)) -- default given name (Manabu)
end

local function setup_rich_player()
  setup_player_name()
  slot_set(OBJ.Player, 9,  smallint(80))     -- 魅力
  slot_set(OBJ.Player, 11, smallint(10))     -- 疲労度
  slot_set(OBJ.Player, 17, smallint(80))     -- 国語
  slot_set(OBJ.Player, 18, smallint(80))     -- 数学
  slot_set(OBJ.Player, 19, smallint(80))     -- 英語
  slot_set(OBJ.Player, 20, smallint(80))     -- 社会
  slot_set(OBJ.Player, 21, smallint(80))     -- 理科
  slot_set(OBJ.Player, 22, smallint(500000)) -- 所持金
end

local function setup_pupils_active()
  for _, p in ipairs(PUPILS) do
    slot_set(p, 25, smallint(80))  -- ラブラブ度
    slot_set(p, 26, smallint(80))  -- 友好度
    slot_set(p, 27, smallint(80))  -- 信頼度
    slot_set(p, 28, smallint(650)) -- 国語
    slot_set(p, 29, smallint(650)) -- 英語
    slot_set(p, 30, smallint(650)) -- 数学
    slot_set(p, 31, smallint(650)) -- 社会
    slot_set(p, 32, smallint(650)) -- 理科
    slot_set(p, 35, TRUE_OOP)      -- 合格 = true
    slot_set(p, 38, FALSE_OOP)     -- 家庭教師状態 = false (currently teaching!)
    slot_set(p, 49, smallint(80))  -- 保護者信頼度
  end
end

local function setup_omake_unlocked()
  assoc_set(ASSOC.TestEnable, TRUE_OOP)
  for _, g in ipairs(GIRLS) do
    slot_set(g, 21, smallint(0x7FFF)) -- tDN (event visuals unlocked)
    slot_set(g, 22, smallint(45000))  -- dateCost (for ScR: score room display)
    slot_set(g, 23, smallint(7))      -- dateCount
    slot_set(g, 24, smallint(0xFF))   -- sflg (karaoke/allgfx unlocked)
  end
  for _, p in ipairs(PUPILS) do
    slot_set(p, 51, smallint(1))      -- 合格回数 = 1 (unlocks SdR, ScR, Agr)
    slot_set(p, 54, smallint(10))     -- lCN = 10 (unlocks EvV)
    slot_set(p, 50, smallint(12))     -- 家庭教師回数
    slot_set(p, 52, smallint(15000))  -- 貢ぎ総額
    slot_set(p, 53, smallint(80000))  -- バイト代総額
    slot_set(p, 55, smallint(12000))  -- pAmount (for ScR: お土産金額)
    slot_set(p, 56, smallint(80000))  -- bAmount
  end
end

-- Movie month DATE table (verified from Tutor>>year:month:day:)
local MOVIE_DATES = {
  [4]  = 729437, -- 1997-04-15 (ALT4.SP)
  [5]  = 729467, -- 1997-05-15 (ALT5.SP)
  [6]  = 729498, -- 1997-06-15 (ALT6.SP)
  [7]  = 729528, -- 1997-07-15 (ALT7.SP)
  [8]  = 729559, -- 1997-08-15 (ALT8.SP)
  [9]  = 729590, -- 1997-09-15 (ALT9.SP)
  [10] = 729620, -- 1997-10-15 (ALT10.SP)
  [11] = 729651, -- 1997-11-15 (ALT11.SP)
  [12] = 729681, -- 1997-12-15 (ALT12.SP)
  [13] = 729712, -- 1998-01-15 (ALT13.SP)
  [14] = 729743, -- 1998-02-15 (ALT14.SP)
}

-- PROJECT 2: Scene recipes (every menu, shop, status, movie, route dialogue, ending, credits)
local SCENES = {
  title = { skip_only = true },

  option = {
    setup = function()
      setup_omake_unlocked()
      -- Skip loadSystemFile at bc[0..3] of Method[7688] (Player>>option) so Omake shows unlocked instead of ???
      local p7688 = obj_ptr(7688)
      local bc0 = p7688 + 4 + 50 * 4
      if peek(bc0) == 0x70 and peek(bc0 + 1) == 0x84 and peek(bc0 + 3) == 0x2B then
        poke(bc0, 0x71)     -- pushTrue (system file loaded -> enables Omake menu item)
        poke(bc0 + 1, 0xA4) -- lJmp +1 -> offset 4 (extPopStore temp 28)
        poke(bc0 + 2, 0x01)
      end
    end,
    emit = function(e) e.call_var(ASSOC.Player, SYM.option) end,
  },
  screen_adjust = {
    emit = function(e) e.call_var(ASSOC.Player, SYM.Sadj) end,
  },
  omake = {
    setup = setup_omake_unlocked,
    emit = function(e) e.call_var(ASSOC.Player, SYM.Omk, { FALSE_OOP }) end,
  },
  omake_event = {
    setup = setup_omake_unlocked,
    emit = function(e) e.call_var(ASSOC.Player, SYM.EvV, { FALSE_OOP }) end,
  },
  omake_sound = {
    setup = setup_omake_unlocked,
    emit = function(e) e.call_var(ASSOC.Player, SYM.SdR, { FALSE_OOP }) end,
  },
  omake_score = {
    setup = setup_omake_unlocked,
    emit = function(e) e.call_var(ASSOC.Player, SYM.ScR, { FALSE_OOP }) end,
  },
  omake_karaoke = {
    setup = setup_omake_unlocked,
    emit = function(e) e.call_var(ASSOC.Player, SYM.KrB, { FALSE_OOP }) end,
  },
  omake_allgfx = {
    setup = setup_omake_unlocked,
    emit = function(e) e.call_var(ASSOC.Player, SYM.Agr, { FALSE_OOP }) end,
  },

  name_entry = {
    emit = function(e) e.call_var(ASSOC.Haruka, SYM.makePlayer) end,
  },
  prologue = {
    emit = function(e) e.call_var(ASSOC.Player, SYM.prologue) end,
  },
  schedule = {
    setup = function()
      setup_rich_player()
      setup_pupils_active()
      assoc_set(ASSOC.IsFirstSched, FALSE_OOP)
    end,
    emit = function(e) e.call_var(ASSOC.Player, SYM.editSched) end,
  },

  -- All 6 pupil status screens (STAT1.SP..STAT6.SP) + pupil personal info card (showInfo)
  status_haruka  = { setup = setup_pupils_active, emit = function(e) e.call_var(ASSOC.Player, SYM.showStatus, { {var=ASSOC.Haruka},  NIL_OOP, NIL_OOP }) end },
  status_nanako  = { setup = setup_pupils_active, emit = function(e) e.call_var(ASSOC.Player, SYM.showStatus, { {var=ASSOC.Nanako},  NIL_OOP, NIL_OOP }) end },
  status_yuuki   = { setup = setup_pupils_active, emit = function(e) e.call_var(ASSOC.Player, SYM.showStatus, { {var=ASSOC.Yuuki},   NIL_OOP, NIL_OOP }) end },
  status_sae     = { setup = setup_pupils_active, emit = function(e) e.call_var(ASSOC.Player, SYM.showStatus, { {var=ASSOC.Sae},     NIL_OOP, NIL_OOP }) end },
  status_remi    = { setup = setup_pupils_active, emit = function(e) e.call_var(ASSOC.Player, SYM.showStatus, { {var=ASSOC.Remi},    NIL_OOP, NIL_OOP }) end },
  status_chihiro = { setup = setup_pupils_active, emit = function(e) e.call_var(ASSOC.Player, SYM.showStatus, { {var=ASSOC.Chihiro}, NIL_OOP, NIL_OOP }) end },
  status_info = {
    setup = function()
      setup_pupils_active()
      setup_omake_unlocked()
    end,
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.STC_NEWB })
      e.call_var(ASSOC.Haruka, SYM.showInfo)
    end,
  },

  -- Shops (SHOP5.SP page 1 + SHOP6.SP page 2)
  shop_dept = {
    setup = setup_rich_player,
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.D_05A_2 })
      e.call_var(ASSOC.Player, SYM.shopping, { SYM.dept, STR.empty, STR.empty })
    end,
  },
  shop_street = {
    setup = setup_rich_player,
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.D_05A_2 })
      e.call_var(ASSOC.Player, SYM.shopping, { SYM.street, STR.empty, STR.empty })
    end,
  },
  shop_conv = {
    setup = setup_rich_player,
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.D_05A_2 })
      e.call_var(ASSOC.Player, SYM.shopping, { SYM.conv, STR.empty, STR.empty })
    end,
  },

  -- Karaoke (SHOP7.SP) & Car rental & Subject selection
  karaoke = {
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.D_09A_2 })
      e.call_var(ASSOC.Player, SYM.karaoke, { NIL_OOP })
    end,
  },
  car_rental = {
    setup = function()
      setup_rich_player()
      setup_pupils_active()
    end,
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.MY_02_XB })
      e.call_var(ASSOC.Player, SYM.rentCar)
    end,
  },
  subject_select = {
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.MY_02_XB })
      e.call_var(ASSOC.Player, SYM.subjSel)
    end,
  },

  -- Save & Load memory card screens
  save_menu = {
    setup = setup_rich_player,
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.MY_02_XB })
      e.call_var(ASSOC.Player, SYM.saveSelect)
    end,
  },
  load_menu = {
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.LOGO_BEG })
      e.call_var(ASSOC.Player, SYM.loadSched)
    end,
  },

  -- Representative dialogue across all 6 pupil routes + 2 GF routes
  dlg_haruka  = { setup = setup_player_name, emit = function(e) e.call_var(ASSOC.Haruka,  SYM.firstTutor) end },
  dlg_nanako  = { setup = setup_player_name, emit = function(e) e.call_var(ASSOC.Nanako,  SYM.firstTutor) end },
  dlg_yuuki   = { setup = setup_player_name, emit = function(e) e.call_var(ASSOC.Yuuki,   SYM.firstTutor) end },
  dlg_sae     = {
    setup = setup_player_name,
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.MY_02_XB })
      e.call_var(ASSOC.Sae, SYM.firstTutor)
    end,
  },
  dlg_remi    = { setup = setup_player_name, emit = function(e) e.call_var(ASSOC.Remi,    SYM.remiMeet)   end },
  dlg_chihiro = { setup = setup_player_name, emit = function(e) e.call_var(ASSOC.Chihiro, SYM.chihiroDog) end },
  dlg_yumiko  = { setup = setup_player_name, emit = function(e) e.call_var(ASSOC.Yumiko,  SYM.gfBday)     end },
  dlg_ayumi   = { setup = setup_player_name, emit = function(e) e.call_var(ASSOC.Ayumi,   SYM.gfBday)     end },
  dlg_choice  = {
    setup = function()
      setup_rich_player()
      assoc_set(ASSOC.BLOCKNO, smallint(1)) -- daytime -> 3 shopping places in select:title: choice box
    end,
    emit = function(e) e.call_var(ASSOC.Player, SYM.shopChoice, { NIL_OOP, NIL_OOP }) end,
  },

  -- Ending, epilogue results (PL_14.T_), and credits (PAGE1..8.SP)
  ending_haruka = {
    setup = function()
      setup_rich_player()
      setup_pupils_active()
      slot_set(OBJ.Haruka, 25, smallint(100))
      assoc_set(ASSOC.DATE, smallint(729760))
    end,
    emit = function(e) e.call_var(ASSOC.Player, SYM.ending) end,
  },
  epilogue_results = {
    setup = function()
      setup_rich_player()
      setup_pupils_active()
      assoc_set(ASSOC.SelectedObj, oop_of(OBJ.Haruka))
    end,
    emit = function(e) e.call_var(ASSOC.Player, SYM.epilogue) end,
  },
  credits = {
    setup = function()
      setup_rich_player()
      setup_pupils_active()
      assoc_set(ASSOC.SelectedObj, oop_of(OBJ.Haruka))
      -- Patch Method[7734] (Player>>epilogue) bytecode 240 -> jump to 269 (skip 4 text result cards straight to PAGE1..8 scroll!)
      local p7734 = obj_ptr(7734)
      local bc_base = p7734 + 4 + 88 * 4
      -- Verify offset 240..244 is: 70 13 84 01 45 (self showStudentsResult: temp3)
      if peek(bc_base + 240) == 0x70 and peek(bc_base + 242) == 0x84 then
        -- lJmp +19 -> 240 + 2 + 19 = 261 (right before FadeOutInTicks save + whiteOut + PAGE1..8 scroll!)
        poke(bc_base + 240, 0xA4)
        poke(bc_base + 241, 19)
      end
    end,
    emit = function(e) e.call_var(ASSOC.Player, SYM.epilogue) end,
  },
}

-- Width probes. Skip intervening questions, never the window under test.
local function method_code(index)
  local p = obj_ptr(index)
  return p + 4 + 4 * peek(p + 2)
end
for name, stop in pairs({blood=0, birthday=1, college=2, club=3}) do
  SCENES[name] = {
    setup = function()
      for j, id in ipairs({7606,7607,7608,7628}) do
        if j <= stop + 1 then poke(method_code(id), 0x78) end -- return self
      end
      slot_set(OBJ.Player, 13, oop_of(7600))
      slot_set(OBJ.Player, 14, oop_of(7601))
    end,
    emit = SCENES.name_entry.emit,
  }
end
SCENES.bio = {
  setup = function()
    SCENES.status_info.setup()
    -- Skip the mask test for locked lines of the card.
    local p = method_code(7490)
    assert(peek(p + 105) == 0x13)
    poke(p + 105, 0xa4)
    poke(p + 106, 44) -- from 107 to 151
    local known = obj_ptr(idx_of(slot_get(OBJ.Haruka,15)))
    for j=0,15 do poke(known + j, 0x80) end
    slot_set(OBJ.Haruka, 7, smallint(0x7fffff))
  end,
  emit = SCENES.status_info.emit,
}
SCENES.score = {
  setup = function()
    setup_omake_unlocked()
    local p = method_code(7702)
    local off = peek(p + 227) == 0x84 and 227 or 222
    assert(peek(p + off) == 0x84)
    poke(p + off, 0x87) -- skip the introductory conversation
    poke(p + off + 1, 0xa4)
    poke(p + off + 2, 1)
  end,
  emit = SCENES.omake_score.emit,
}
SCENES.results = {
  setup = function()
    SCENES.epilogue_results.setup()
    -- makeStudentsResult -> Array with: (self -> (self text at ID 1160))
    local p = method_code(7720)
    for i,v in ipairs({0x40,0x70,0x70,0x81,0x84,0x88,0xca,0xe7,0xea,0x7c}) do poke(p+i-1,v) end
  end,
  emit = SCENES.epilogue_results.emit,
}
SCENES.quiz = {
  emit = function(e)
    e.call_var(ASSOC.Player, SYM.BG, { STR.MY_02_XB })
    e.push_var(ASSOC.Player)
    e.push_var(ASSOC.Player)
    e.push_int(1583) -- PL_16_0001
    e.b(0xca)
    e.send(oop_of(4147),1) -- quizAns:
    e.b(0x87)
  end,
}
SCENES.film = {
  emit = function(e)
    e.call_var(ASSOC.Player, SYM.BG, { STR.MY_02_XB })
    -- Array with: the title portion of PL_19_0102, after metadata.
    e.push_var(2550)
    e.push_var(587)
    e.push_var(ASSOC.Player)
    e.push_int(2814)
    e.b(0xca,0x81,0x80,6,0x81,0x80,31)
    e.send(oop_of(1227),2)
    e.send(oop_of(1017),1)
    e.push_lit(oop_of(8049))
    e.send(oop_of(3092),2)
    e.b(0x87)
  end,
}
-- Use the actual list selectors, with a representative table and title.
for name, spec in pairs({topics={9558,7798,3}, school={6000,7760},
                        songs={5657,8049}, subjects={6067,7805}, dates={5651,7805},
                        items={7109,7805}, names={5457,7805}}) do
  SCENES[name] = {
    setup = function()
      if name == 'names' then
        for j,id in ipairs({2584,2587,2590,2594}) do slot_set(5457,j-1,oop_of(id)) end
      elseif name == 'topics' then
        -- Isolate four eligible zMap entries in a four-element array.
        for j=0,3 do slot_set(7813,j,slot_get(9558,j+1)) end
      end
    end,
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.MY_02_XB })
      if spec[3] then
        e.call_var(2550, oop_of(4017), {oop_of(7813),oop_of(spec[2]),TRUE_OOP,{int=spec[3]}})
      else
        e.call_var(2550, oop_of(3092), {oop_of(spec[1]),oop_of(spec[2])})
      end
    end,
  }
end
-- Pass representative runtime fragments through the game's message renderer.
for name, indices in pairs({cards={5183,7662,7663},
                            campus={2643,2646,2650}}) do
  SCENES[name] = {
    setup = function()
      for j,id in ipairs(indices) do slot_set(7813,j-1,oop_of(id)) end
      if #indices == 3 then slot_set(7813,3,oop_of(2507)) end
    end,
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.MY_02_XB })
      e.call_var(2550, oop_of(4017), {oop_of(7813),oop_of(7805),TRUE_OOP,{int=3}})
    end,
  }
end
SCENES.substitution = {
  emit = function(e)
    e.call_var(ASSOC.Player, SYM.BG, { STR.MY_02_XB })
    e.call_var(ASSOC.PsxSystem, oop_of(3552), {{int=3}})
    e.call_var(ASSOC.Player, SYM.SHOWMSG)
    e.call_var(ASSOC.Player, SYM.clearAll)
    for _, id in ipairs({5843,3182,2573,8149}) do
      e.call_var(2550, oop_of(3009), {oop_of(id)})
    end
    e.call_var(2550, oop_of(3107))
  end,
}
SCENES.missing = {
  emit = function(e)
    e.call_var(ASSOC.Player, SYM.BG, { STR.MY_02_XB })
    e.call_var(ASSOC.PsxSystem, oop_of(3552), {{int=3}})
    e.call_var(ASSOC.Player, SYM.SHOWMSG)
    -- CheckBG:hideFg: with a sequence name (no such background).
    e.call_var(ASSOC.Player, oop_of(3590), {oop_of(7630),FALSE_OOP})
  end,
}


-- Add all 11 monthly movie theater marquees (ALT4.SP .. ALT14.SP)
for m = 4, 14 do
  local name = string.format("movie_%02d", m)
  local date_val = MOVIE_DATES[m]
  SCENES[name] = {
    setup = function()
      setup_rich_player()
      assoc_set(ASSOC.DATE, smallint(date_val))
    end,
    emit = function(e)
      e.call_var(ASSOC.Player, SYM.BG, { STR.D_04A_1 })
      e.call_var(ASSOC.Player, SYM.movieSel, { {var=ASSOC.Haruka} })
    end,
  }
end

-- PROJECT 4: Opt-in cheats, applied every frame once OT is relocated
local ot_ready = false
local function cheats()
  if not ot_ready then return end
  if GOD then
    slot_set(OBJ.Player, 11, smallint(0))      -- 疲労度 = 0
    slot_set(OBJ.Player, 32, TRUE_OOP)         -- 健康 = true
    slot_set(OBJ.Player, 22, smallint(999999)) -- 所持金 = 999999
  end
  if NOENC then
    slot_set(OBJ.Player, 32, TRUE_OOP)         -- 健康 = true (no illness)
  end
  if FAST then
    assoc_set(ASSOC.AddWaitTick, smallint(0))
    assoc_set(ASSOC.FadeOutInTicks, smallint(1))
    assoc_set(ASSOC.TestEnable, TRUE_OOP)
  end
end

local has_scene = SCENE ~= nil and SCENE ~= ""
if has_scene and not SCENES[SCENE] then
  error("warp.lua: no scene " .. tostring(SCENE))
end

local patched_boot = false
local warped = not has_scene
local last_ok = nil

local function patch_method(idx, lits, bc)
  local p = obj_ptr(idx)
  for i, oop in ipairs(lits) do
    w32(p + 4 + (i - 1) * 4, oop)
  end
  local bc_base = p + 4 + 28 * 4 -- Method[9434] has 28 literals
  for i, byte in ipairs(bc) do
    poke(bc_base + (i - 1), byte)
  end
end

L.on_frame(function(n)
  -- Detect OT relocation completion (Method[9435] val >= 0x80000 and b5 >= 0x80)
  if not ot_ready then
    local p9435 = obj_ptr(9435)
    local b5 = peek(0x10000 + 9435 * 8 + 5)
    if b5 >= 0x80 and p9435 >= 0x80000 then
      ot_ready = true
      if has_scene and not patched_boot then
        patched_boot = true
        -- Skip MYCOM logo + FMV + Logo in Method[9435] (bc90: lJmp -> 106)
        local bc90 = p9435 + 4 + 37 * 4 + 90
        if peek(bc90) == 0x70 and peek(bc90 + 1) == 0x83 then
          poke(bc90, 0xA4)
          poke(bc90 + 1, 0x0E)
        end
        local spec = SCENES[SCENE]
        if spec.skip_only then
          warped = true
          L.log("WARP " .. SCENE .. " frame " .. n)
        else
          local lits, bc = build_trampoline(spec.emit)
          patch_method(9434, lits, bc)
        end
      end
    end
  end

  cheats()

  -- Complete handshake once initKojin + initSchedule + restart finished
  if ot_ready and has_scene and not warped then
    if assoc_get(ASSOC.Handshake) == smallint(1000) then
      local spec = SCENES[SCENE]
      if spec.setup then spec.setup() end
      assoc_set(ASSOC.Handshake, smallint(1))
      warped = true
      L.log("WARP " .. SCENE .. " frame " .. n)
    end
  end

  if ot_ready and SCENE_FLAG then
    local cur = read_flag(SCENE_FLAG)
    local ok = warped and (cur == SCENE_VAL)
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end

  if PROBE_FLAGS and ot_ready and (n % 200 == 0) then
    L.log(string.format("FLAGS f=%d BG=0x%04X(%q) FG=0x%04X(%q) SEQ=0x%04X(%q) TB=0x%04X SG=%d MW=%d MWP=%d DATE=%d",
      n,
      read_flag(0x8001D1A0), (idx_of(assoc_get(ASSOC.LastBGNAME)) and obj_bytes(idx_of(assoc_get(ASSOC.LastBGNAME))) or ""),
      read_flag(0x8001D1B0), (idx_of(assoc_get(ASSOC.LastFG)) and obj_bytes(idx_of(assoc_get(ASSOC.LastFG))) or ""),
      read_flag(0x8001D1C8), (idx_of(assoc_get(ASSOC.LastSEQ)) and obj_bytes(idx_of(assoc_get(ASSOC.LastSEQ))) or ""),
      read_flag(0x8001D200),
      read_flag(0x8001CAF0),
      read_flag(0x8001CB30),
      read_flag(0x8001CBC0),
      read_flag(0x80014E68)))
  end
end)
