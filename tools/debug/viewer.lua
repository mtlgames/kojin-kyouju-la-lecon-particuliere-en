-- String viewer (tools/debug/viewer.lua): boots cold, skips intro, and displays any range of .T_ block IDs
-- through the game's own MessageWindow (Screen>>conversation:with:), taking one screenshot per page and logging
-- TEXT <hex_id> for textcover.py.
--
-- Usage:
--   emu.py build/kojin_en.cue --out work/qa/view_oh --script tools/debug/viewer.lua \
--       --var "VIEW_CLS='Haruka'" --var "VIEW_FROM=9" --var "VIEW_TO=12" \
--       --mash 35 --mash-key circle --frames 4000 --sheet
--
-- VIEW_CLS: Haruka, Nanako, Yuuki, Sae, Remi, Chihiro, Yumiko, Ayumi, Player
-- Optional: VIEW_BG (default 'MY_02_XB'), VIEW_SHOTS (default 1; set 0 to log TEXT only without screenshots)

local mem = PCSX.getMemPtr()

local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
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

local NIL_OOP   = 0x10008
local TRUE_OOP  = 0x10010
local FALSE_OOP = 0x10018
local function oop_of(idx) return 0x10000 + idx * 8 end
local function smallint(n)
  if n < 0 then n = n + 0x80000000 end
  return (n * 2) + 1
end
local function obj_ptr(idx) return r32(0x10000 + idx * 8) end
local function assoc_get(idx)
  local p = obj_ptr(idx)
  return p >= 0x10000 and r32(p + 4) or 0
end
local function assoc_set(idx, oop)
  local p = obj_ptr(idx)
  if p >= 0x10000 then w32(p + 4, oop) end
end
local function slot_set(idx, slot, oop)
  local p = obj_ptr(idx)
  if p >= 0x10000 then w32(p + slot * 4, oop) end
end

local ASSOC = {
  PsxSystem      = 6406,
  Player         = 5295,
  Screen         = 2550,
  CurId          = 9015, -- #カウンタ (loop variable + Lua handshake)
  XaOn           = 2542,
  BmOn           = 2543,
  FadeOutInTicks = 6477,
  AddWaitTick    = 6501,
  TestEnable     = 6439,
}

-- Character class specs: { assoc_idx, class_idx, obj_idx, code_prefix, bank_id (0..8) }
local CHARS = {
  Haruka  = { assoc = 5296, cls = 5509, obj = 6416, prefix = "OH", bank = 0 },
  Nanako  = { assoc = 5298, cls = 5527, obj = 6423, prefix = "ON", bank = 1 },
  Yuuki   = { assoc = 5299, cls = 5427, obj = 6456, prefix = "OY", bank = 2 },
  Sae     = { assoc = 5301, cls = 5453, obj = 6480, prefix = "OS", bank = 3 },
  Remi    = { assoc = 5302, cls = 5478, obj = 6516, prefix = "OR", bank = 4 },
  Chihiro = { assoc = 5304, cls = 5504, obj = 6532, prefix = "OC", bank = 5 },
  Yumiko  = { assoc = 5305, cls = 5556, obj = 6571, prefix = "GY", bank = 6 },
  Ayumi   = { assoc = 5306, cls = 5570, obj = 6600, prefix = "GA", bank = 7 },
  Player  = { assoc = 5295, cls = 5118, obj = 6336, prefix = "PL", bank = 8 },
}

local SYM = {
  waitTicks = oop_of(2973), -- #waitTicks:
  BG        = oop_of(3084), -- #BG:
  setMsgWnd = oop_of(3552), -- #setMsgWnd:
  SHOWMSG   = oop_of(3925), -- #SHOWMSG
  clearAll  = oop_of(3101), -- #clearAll
  at        = oop_of(34),   -- #at:
  convWith  = oop_of(2934), -- #conversation:with:
  flush     = oop_of(3237), -- #flush
}
local STR_BG = oop_of(7100) -- 'MY_02_XB'

local cls_name = VIEW_CLS or "Haruka"
local spec = CHARS[cls_name]
assert(spec, "viewer.lua: unknown VIEW_CLS " .. tostring(cls_name))
local from_id = tonumber(VIEW_FROM) or 1
local to_id   = tonumber(VIEW_TO) or from_id
local do_shots = (VIEW_SHOTS == nil) or (VIEW_SHOTS ~= 0 and VIEW_SHOTS ~= false)

-- Build Smalltalk loop inside Method[9434] (28 literals, 113 bytecode bytes):
--   CurId := 10000; [CurId = 10000] whileTrue: [PsxSystem waitTicks: 1].
--   Player BG: 'MY_02_XB'.
--   PsxSystem setMsgWnd: 3.
--   [CurId <= to_id] whileTrue: [
--     Screen conversation: (CLS at: CurId) with: RECV.
--     PsxSystem waitTicks: 18.
--     RECV clearAll.
--     CurId := CurId + 1.
--   ].
--   CurId := 20000.
--   [true] whileTrue: [PsxSystem waitTicks: 60].
local function build_viewer_method()
  local lits = {
    oop_of(ASSOC.PsxSystem),  -- [0]
    oop_of(ASSOC.CurId),      -- [1]
    SYM.waitTicks,            -- [2]
    oop_of(ASSOC.Player),     -- [3]
    SYM.BG,                   -- [4]
    STR_BG,                   -- [5]
    SYM.setMsgWnd,            -- [6]
    oop_of(ASSOC.Screen),     -- [7]
    oop_of(spec.cls),         -- [8] (literal OOP of character Class!)
    SYM.at,                   -- [9]
    oop_of(spec.assoc),       -- [10] (Assoc of receiver instance)
    SYM.convWith,             -- [11]
    SYM.clearAll,             -- [12]
    smallint(to_id),          -- [13]
    smallint(10000),          -- [14]
    smallint(20000),          -- [15]
    SYM.flush,                -- [16]
  }
  local bc = {}
  local function b(...)
    for i = 1, select("#", ...) do bc[#bc + 1] = select(i, ...) end
  end
  local function push_int(n)
    if n == 0 then b(0x75)
    elseif n == 1 then b(0x76)
    elseif n == 2 then b(0x77)
    elseif n >= 0 and n <= 8191 then
      b(0x81, 0x80 + math.floor(n / 256), n % 256)
    end
  end

  -- Handshake: CurId := 10000; [CurId = 10000] whileTrue: [PsxSystem waitTicks: 1]
  b(0x2E) -- pushLit [14] (10000)
  b(0x82, 0xC1) -- extPopStore litVar 1 (CurId)
  local w_pc = #bc
  b(0x41, 0x2E, 0xB6) -- CurId = 10000
  local w_jf = #bc + 1
  b(0xAC, 0x00)
  b(0x40, 0x76, 0x84, 0x01, 0x02, 0x87) -- PsxSystem waitTicks: 1; pop
  local w_back = w_pc - (#bc + 2)
  b(0xA4 + math.floor(w_back / 256), w_back % 256)
  bc[w_jf + 1] = #bc - (w_jf + 1)

  -- Player BG: 'MY_02_XB'; PsxSystem setMsgWnd: 3
  b(0x43, 0x25, 0x84, 0x01, 0x04, 0x87)
  b(0x40); push_int(3); b(0x84, 0x01, 0x06, 0x87)

  -- Loop: [CurId <= to_id] whileTrue: [...]
  local loop_pc = #bc
  b(0x41, 0x2D, 0xB4) -- CurId <= lit[13] (to_id)
  local l_jf = #bc + 1
  b(0xAC, 0x00)

  -- Screen conversation: (CLS at: CurId) with: RECV
  b(0x47)             -- pushLitVar 7 (Screen)
  b(0x28)             -- pushLit 8 (CLS)
  b(0x41)             -- pushLitVar 1 (CurId)
  b(0x84, 0x01, 0x09) -- send1 #at:
  b(0x4A)             -- pushLitVar 10 (RECV)
  b(0x84, 0x02, 0x0B) -- send2 #conversation:with:
  b(0x87)             -- pop

  -- Screen flush; PsxSystem waitTicks: 24 (flushes no-hitAnyKey strings cleanly)
  b(0x47, 0x84, 0x00, 0x10, 0x87)
  b(0x40); push_int(24); b(0x84, 0x01, 0x02, 0x87)

  -- RECV clearAll
  b(0x4A, 0x84, 0x00, 0x0C, 0x87)

  -- CurId := CurId + 1
  b(0x41, 0x76, 0xB0, 0x82, 0xC1)

  -- Jump back to loop_pc
  local l_back = loop_pc - (#bc + 2)
  b(0xA4 + math.floor(l_back / 256), l_back % 256)
  bc[l_jf + 1] = #bc - (l_jf + 1)

  -- Done sentinel: CurId := 20000
  b(0x2F, 0x82, 0xC1)

  -- Idle loop
  local idle_pc = #bc
  b(0x40); push_int(60); b(0x84, 0x01, 0x02, 0x87)
  local i_back = idle_pc - (#bc + 2)
  b(0xA4 + math.floor(i_back / 256), i_back % 256)

  assert(#bc <= 113, "viewer.lua: bytecode too large: " .. #bc)
  return lits, bc
end

local ASSOC_MYSTATOK = 6490 -- #MySTATOK: true ONLY while waiting at hitAnyKey (String class>>read)!
local ASSOC_TICKWAIT = 6436 -- #TickWait: > 0 during post-block waitTicks: before clearAll

local ot_ready = false
local started = false
local last_id = -1
local page_num = 0
local wait_shot_delay = 0
local prev_wait = false
local block_had_shot = false
local post_shot_done = false

L.on_frame(function(n)
  if not ot_ready then
    local p9435 = obj_ptr(9435)
    local b5 = peek(0x10000 + 9435 * 8 + 5)
    if b5 >= 0x80 and p9435 >= 0x80000 then
      ot_ready = true
      -- Skip intro in Method[9435]
      local bc90 = p9435 + 4 + 37 * 4 + 90
      if peek(bc90) == 0x70 and peek(bc90 + 1) == 0x83 then
        poke(bc90, 0xA4)
        poke(bc90 + 1, 0x0E)
      end
      -- Patch Method[9434] with viewer loop
      local lits, bc = build_viewer_method()
      local p9434 = obj_ptr(9434)
      for i, oop in ipairs(lits) do w32(p9434 + 4 + (i - 1) * 4, oop) end
      local bc_base = p9434 + 4 + 28 * 4
      for i, byte in ipairs(bc) do poke(bc_base + (i - 1), byte) end
    end
    return
  end

  -- Fast text & no XA stalls during string viewing
  assoc_set(ASSOC.AddWaitTick, smallint(0))
  assoc_set(ASSOC.FadeOutInTicks, smallint(1))
  assoc_set(ASSOC.XaOn, FALSE_OOP)
  assoc_set(ASSOC.BmOn, FALSE_OOP)

  if not started then
    if assoc_get(ASSOC.CurId) == smallint(10000) then
      started = true
      -- Clear MySTATOK before starting so boot state never triggers a false page-0 shot
      assoc_set(ASSOC_MYSTATOK, FALSE_OOP)
      prev_wait = false
      -- Initialize realistic player/pupil state for interpolated strings
      slot_set(6336, 22, smallint(500000))
      assoc_set(ASSOC.CurId, smallint(from_id))
      L.log(string.format("VIEW_START %s %d..%d frame %d", cls_name, from_id, to_id, n))
    end
    return
  end

  local cur_oop = assoc_get(ASSOC.CurId)
  if (cur_oop % 2) ~= 1 then return end
  local cur_id = math.floor(cur_oop / 2)

  if cur_id == 20000 then
    L.log(string.format("VIEW_DONE %s %d..%d frame %d", cls_name, from_id, to_id, n))
    L.stop()
    return
  end

  if cur_id ~= last_id and cur_id >= from_id and cur_id <= to_id then
    last_id = cur_id
    page_num = 0
    prev_wait = false
    wait_shot_delay = 0
    block_had_shot = false
    post_shot_done = false
    -- Log in textcover.py format: TEXT <hex id>, where upper byte = bank (0..8), lower 16 bits = block id
    local global_id = spec.bank * 65536 + cur_id
    L.log(string.format("TEXT %06X %s:%d", global_id, spec.prefix, cur_id))
  end

  -- Exact hitAnyKey detection via Assoc(#MySTATOK): true while waiting for button press
  local in_wait = (assoc_get(ASSOC_MYSTATOK) == TRUE_OOP)
  if in_wait and not prev_wait then
    wait_shot_delay = 3 -- wait 3 frames for GPU to finish flushing page
  elseif not in_wait then
    wait_shot_delay = 0
  end
  prev_wait = in_wait

  if do_shots and wait_shot_delay > 0 then
    wait_shot_delay = wait_shot_delay - 1
    if wait_shot_delay == 0 then
      page_num = page_num + 1
      block_had_shot = true
      L.shot(string.format("%s_%04d_p%02d", spec.prefix, cur_id, page_num))
    end
  end

  -- Fallback for no-hitAnyKey blocks (e.g. PL_12.T_ UI strings): capture during post-block waitTicks: 24
  if do_shots and not block_had_shot and not post_shot_done then
    local tw_oop = assoc_get(ASSOC_TICKWAIT)
    if (tw_oop % 2) == 1 then
      local tw = math.floor(tw_oop / 2)
      if tw >= 6 and tw <= 22 then
        post_shot_done = true
        page_num = page_num + 1
        L.shot(string.format("%s_%04d_p%02d", spec.prefix, cur_id, page_num))
      end
    end
  end
end)
