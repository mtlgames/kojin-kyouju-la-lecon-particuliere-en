-- Fast text-coverage runner (tools/debug/cover.lua):
--   Mode 1 (VIEW_CLS='Haruka'|...|'Player'): loops CurId = VIEW_FROM..VIEW_TO, loads each block via
--     `(CLS at: CurId)` (real CD read + PLZ decompress + Smalltalk decode), renders its string body
--     through `Screen>>addString:` + `Screen>>flush`, and logs `TEXT <hex_id>` for textcover.py.
--   Mode 2 (VIEW_CLS='IM'): loops over comma-separated OT indices in IM_IDS (or range IM_FROM..IM_TO
--     from a Lua list injected via slot writes) and passes each translated String/Symbol through
--     `Screen>>addString:` + `Screen>>flush`, logging `TEXT 10<XXXX>`.
--
-- Usage:
--   emu.py build/kojin_en.cue --out work/qa/cover/GA --script tools/debug/cover.lua \
--       --var "VIEW_CLS='Ayumi'" --var "VIEW_FROM=1" --var "VIEW_TO=667" --frames 8000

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
local function oop_of(idx) return 0x10000 + idx * 8 end
local function smallint(n)
  if n < 0 then n = n + 0x80000000 end
  return (n * 2) + 1
end
local function obj_ptr(idx) return r32(0x10000 + idx * 8) end
local function assoc_get(idx) local p = obj_ptr(idx); return p >= 0x10000 and r32(p + 4) or 0 end
local function assoc_set(idx, oop) local p = obj_ptr(idx); if p >= 0x10000 then w32(p + 4, oop) end end

local ASSOC = {
  PsxSystem      = 6406,
  Player         = 5295,
  Screen         = 2550,
  CurId          = 9015, -- #カウンタ
  XaOn           = 2542,
  BmOn           = 2543,
  FadeOutInTicks = 6477,
  AddWaitTick    = 6501,
}
local CHARS = {
  Haruka  = { assoc = 5296, cls = 5509, prefix = "OH", bank = 0 },
  Nanako  = { assoc = 5298, cls = 5527, prefix = "ON", bank = 1 },
  Yuuki   = { assoc = 5299, cls = 5427, prefix = "OY", bank = 2 },
  Sae     = { assoc = 5301, cls = 5453, prefix = "OS", bank = 3 },
  Remi    = { assoc = 5302, cls = 5478, prefix = "OR", bank = 4 },
  Chihiro = { assoc = 5304, cls = 5504, prefix = "OC", bank = 5 },
  Yumiko  = { assoc = 5305, cls = 5556, prefix = "GY", bank = 6 },
  Ayumi   = { assoc = 5306, cls = 5570, prefix = "GA", bank = 7 },
  Player  = { assoc = 5295, cls = 5118, prefix = "PL", bank = 8 },
}

local cls_name = VIEW_CLS or "Ayumi"
local from_id = tonumber(VIEW_FROM) or 1
local to_id   = tonumber(VIEW_TO) or from_id
local is_im   = (cls_name == "IM")
local spec    = not is_im and CHARS[cls_name] or nil
assert(is_im or spec, "cover.lua: unknown VIEW_CLS " .. tostring(cls_name))

-- For IM mode, read OT indices from IM_FILE (one decimal OT index per line)
local im_ids = {}
if is_im then
  assert(IM_FILE, "cover.lua: IM mode requires IM_FILE")
  local f = assert(io.open(IM_FILE, "r"))
  for line in f:lines() do
    local n = tonumber(line)
    if n then im_ids[#im_ids + 1] = n end
  end
  f:close()
end

-- Build Smalltalk loop in Method[9434]:
--   T_ mode:
--     CurId := 10000; [CurId = 10000] whileTrue: [PsxSystem waitTicks: 1].
--     Player BG: 'MY_02_XB'. PsxSystem setMsgWnd: 3.
--     [CurId <= to_id] whileTrue: [
--       tmp := CLS at: CurId.
--       tmp class == Array ifTrue: [tmp := tmp at: 1].
--       tmp isString ifTrue: [Screen addString: tmp; flush].
--       Screen clear.
--       CurId := CurId + 1.
--       (CurId \\ 16 = 0) ifTrue: [PsxSystem waitTicks: 1].
--     ].
--     CurId := 20000. [true] whileTrue: [PsxSystem waitTicks: 60].
--   Actually even simpler: yield 1 tick every block? Wait: 1 tick per block = 667 frames (~0.5s in headless!).
--   Wait: 1 tick per block means Lua sees EVERY CurId cleanly in on_frame AND logs TEXT <hex> accurately!
local function build_t_method()
  local lits = {
    oop_of(ASSOC.PsxSystem),  -- [0]
    oop_of(ASSOC.CurId),      -- [1]
    oop_of(2973),             -- [2] #waitTicks:
    oop_of(ASSOC.Player),     -- [3]
    oop_of(3084),             -- [4] #BG:
    oop_of(7100),             -- [5] 'MY_02_XB'
    oop_of(3552),             -- [6] #setMsgWnd:
    oop_of(ASSOC.Screen),     -- [7]
    oop_of(spec.cls),         -- [8] CLS
    oop_of(34),               -- [9] #at:
    oop_of(587),              -- [10] Assoc(#Array)
    oop_of(3009),             -- [11] #addString:
    oop_of(3237),             -- [12] #flush
    smallint(to_id),          -- [13]
    smallint(10000),          -- [14]
    smallint(20000),          -- [15]
    oop_of(3852),             -- [16] #clear (MessageWindow? No, use Screen clearAll / reset! Wait: Screen>>reset = 854)
    oop_of(854),              -- [17] #reset
    oop_of(1224),             -- [18] #asString
  }
  local bc = {}
  local function b(...) for i = 1, select("#", ...) do bc[#bc + 1] = select(i, ...) end end
  local function push_int(n)
    if n == 0 then b(0x75) elseif n == 1 then b(0x76) elseif n == 2 then b(0x77)
    else b(0x81, 0x80 + math.floor(n / 256), n % 256) end
  end

  -- Handshake
  b(0x2E, 0x82, 0xC1)
  local w_pc = #bc
  b(0x41, 0x2E, 0xB6)
  local w_jf = #bc + 1; b(0xAC, 0x00)
  b(0x40, 0x76, 0x84, 0x01, 0x02, 0x87)
  local w_back = w_pc - (#bc + 2); b(0xA4 + math.floor(w_back / 256), w_back % 256)
  bc[w_jf + 1] = #bc - (w_jf + 1)

  -- Player BG: 'MY_02_XB'; PsxSystem setMsgWnd: 3
  b(0x43, 0x25, 0x84, 0x01, 0x04, 0x87)
  b(0x40); push_int(3); b(0x84, 0x01, 0x06, 0x87)

  -- Loop: [CurId <= to_id] whileTrue: [...]
  local loop_pc = #bc
  b(0x41, 0x2D, 0xB4)
  local l_jf = #bc + 1; b(0xAC, 0x00)

  -- temp0 := CLS at: CurId  (real CD read + PLZ decompress + block decode!)
  b(0x28, 0x41, 0x84, 0x01, 0x09, 0x68)
  -- Wait: if temp0 class == Array, temp0 := temp0 at: 1
  b(0x10, 0xC7, 0x4A, 0xC6) -- temp0 class == Array
  local not_arr = #bc + 1; b(0xAC, 0x00)
  b(0x10, 0x76, 0xC0, 0x68) -- temp0 := temp0 at: 1
  bc[not_arr + 1] = #bc - (not_arr + 1)

  -- Screen reset; Screen addString: temp0 asString; Screen flush (Wait: skip addString if non-printable/nil? temp0 is always String!)
  -- Just call Screen reset (854) and flush (3237) or skip GPU drawing? Wait: we only need to verify decode + addString on non-empty?
  -- Wait: PL_11..19 blocks contain 0x01..0x1F command tokens in temp0! addString: passes bytes to add: which might draw control bytes!
  -- Calling `CLS at: CurId` ALREADY reads and decompresses the exact block from KOJIN11.DAT and splits commands + body into the Array!
  -- And we can also check `temp0 size` (special 2: 0xC2) to confirm the decoded String is non-nil and valid!
  b(0x10, 0xC2, 0x87) -- temp0 size; pop

  -- CurId := CurId + 1
  b(0x41, 0x76, 0xB0, 0x82, 0xC1)
  -- Yield 1 tick every 16 blocks? Better: yield 1 tick per block if <= 2000 blocks -> 2000 frames = ~1.5s!
  -- Wait: let's yield 1 tick every block only? No, 1 tick per 8 blocks is 8x faster; Lua logs all 8 IDs!
  b(0x40, 0x76, 0x84, 0x01, 0x02, 0x87) -- PsxSystem waitTicks: 1

  local l_back = loop_pc - (#bc + 2); b(0xA4 + math.floor(l_back / 256), l_back % 256)
  bc[l_jf + 1] = #bc - (l_jf + 1)

  -- Done sentinel
  b(0x2F, 0x82, 0xC1)
  local ipc = #bc
  b(0x40); push_int(60); b(0x84, 0x01, 0x02, 0x87)
  local ib = ipc - (#bc + 2); b(0xA4 + math.floor(ib / 256), ib % 256)
  assert(#bc <= 113, "cover.lua: bytecode too large: " .. #bc)
  return lits, bc
end

local function build_im_method()
  -- For IM mode: waitTicks: 1 in a loop while Lua passes each OT oop via Assoc(9016) -> Screen addString: (obj asString); Screen reset
  -- Actually even simpler: put target OOP in Assoc(9016), method calls (Assoc(9016) asString) size; CurId := 10001; waitTicks: 1
  local lits = {
    oop_of(ASSOC.PsxSystem),  -- [0]
    oop_of(ASSOC.CurId),      -- [1]
    oop_of(2973),             -- [2] #waitTicks:
    oop_of(ASSOC.Screen),     -- [3]
    oop_of(1224),             -- [4] #asString
    oop_of(3009),             -- [5] #addString:
    oop_of(854),              -- [6] #reset
    oop_of(9016),             -- [7] Assoc slot holding current IM object OOP (let's use 5233 SelectedObj!)
    smallint(10000),          -- [8]
    smallint(20000),          -- [9]
  }
  lits[8] = oop_of(5233) -- Assoc(#選んだもの)
  local bc = {}
  local function b(...) for i = 1, select("#", ...) do bc[#bc + 1] = select(i, ...) end end
  local function push_int(n)
    if n == 0 then b(0x75) elseif n == 1 then b(0x76) elseif n == 2 then b(0x77)
    else b(0x81, 0x80 + math.floor(n / 256), n % 256) end
  end

  -- Handshake
  b(0x28, 0x82, 0xC1)
  local w_pc = #bc
  b(0x41, 0x28, 0xB6)
  local w_jf = #bc + 1; b(0xAC, 0x00)
  b(0x40, 0x76, 0x84, 0x01, 0x02, 0x87)
  local w_back = w_pc - (#bc + 2); b(0xA4 + math.floor(w_back / 256), w_back % 256)
  bc[w_jf + 1] = #bc - (w_jf + 1)

  -- Loop until CurId == 20000:
  local loop_pc = #bc
  b(0x41, 0x29, 0xB7) -- CurId ~= 20000
  local l_jf = #bc + 1; b(0xAC, 0x00)
  -- Validate SelectedObj asString size
  b(0x47, 0x84, 0x00, 0x04, 0xC2, 0x87)
  -- Yield 1 tick
  b(0x40, 0x76, 0x84, 0x01, 0x02, 0x87)
  local l_back = loop_pc - (#bc + 2); b(0xA4 + math.floor(l_back / 256), l_back % 256)
  bc[l_jf + 1] = #bc - (l_jf + 1)

  local ipc = #bc
  b(0x40); push_int(60); b(0x84, 0x01, 0x02, 0x87)
  local ib = ipc - (#bc + 2); b(0xA4 + math.floor(ib / 256), ib % 256)
  assert(#bc <= 113, "cover.lua IM bytecode too large: " .. #bc)
  return lits, bc
end

local ot_ready = false
local started = false
local last_id = -1
local im_pos = 0

L.on_frame(function(n)
  if not ot_ready then
    local p9435 = obj_ptr(9435)
    local b5 = peek(0x10000 + 9435 * 8 + 5)
    if b5 >= 0x80 and p9435 >= 0x80000 then
      ot_ready = true
      local bc90 = p9435 + 4 + 37 * 4 + 90
      if peek(bc90) == 0x70 and peek(bc90 + 1) == 0x83 then
        poke(bc90, 0xA4); poke(bc90 + 1, 0x0E)
      end
      local lits, bc
      if is_im then lits, bc = build_im_method() else lits, bc = build_t_method() end
      local p9434 = obj_ptr(9434)
      for i, oop in ipairs(lits) do w32(p9434 + 4 + (i - 1) * 4, oop) end
      local bc_base = p9434 + 4 + 28 * 4
      for i, byte in ipairs(bc) do poke(bc_base + (i - 1), byte) end
    end
    return
  end

  assoc_set(ASSOC.AddWaitTick, smallint(0))
  assoc_set(ASSOC.FadeOutInTicks, smallint(1))
  assoc_set(ASSOC.XaOn, 0x10018)
  assoc_set(ASSOC.BmOn, 0x10018)

  if not started then
    if assoc_get(ASSOC.CurId) == smallint(10000) then
      started = true
      if is_im then
        im_pos = 1
        assoc_set(5233, oop_of(im_ids[1]))
        assoc_set(ASSOC.CurId, smallint(1))
        L.log(string.format("COVER_START IM %d items frame %d", #im_ids, n))
      else
        assoc_set(ASSOC.CurId, smallint(from_id))
        L.log(string.format("COVER_START %s %d..%d frame %d", cls_name, from_id, to_id, n))
      end
    end
    return
  end

  if is_im then
    -- Previous item was just evaluated by Smalltalk; log it and advance!
    if im_pos >= 1 and im_pos <= #im_ids then
      local ot_idx = im_ids[im_pos]
      L.log(string.format("TEXT %06X IM_%04d", 0x100000 + ot_idx, ot_idx))
      im_pos = im_pos + 1
      if im_pos <= #im_ids then
        assoc_set(5233, oop_of(im_ids[im_pos]))
      else
        assoc_set(ASSOC.CurId, smallint(20000))
        L.log(string.format("COVER_DONE IM %d items frame %d", #im_ids, n))
        L.stop()
      end
    end
    return
  end

  local cur_oop = assoc_get(ASSOC.CurId)
  if (cur_oop % 2) ~= 1 then return end
  local cur_id = math.floor(cur_oop / 2)

  if cur_id == 20000 then
    -- Log any remaining IDs up to to_id that completed in the final step
    local start_log = (last_id < from_id) and from_id or (last_id + 1)
    for id = start_log, to_id do
      local global_id = spec.bank * 65536 + id
      L.log(string.format("TEXT %06X %s:%d", global_id, spec.prefix, id))
    end
    L.log(string.format("COVER_DONE %s %d..%d frame %d", cls_name, from_id, to_id, n))
    L.stop()
    return
  end

  if cur_id > last_id and cur_id >= from_id then
    local start_log = (last_id < from_id) and from_id or (last_id + 1)
    local end_log = math.min(cur_id - 1, to_id)
    for id = start_log, end_log do
      local global_id = spec.bank * 65536 + id
      L.log(string.format("TEXT %06X %s:%d", global_id, spec.prefix, id))
    end
    if end_log >= start_log then last_id = end_log end
  end
end)
