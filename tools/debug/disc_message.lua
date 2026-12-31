-- Exercise the native CD error window on the next Smalltalk draw.
-- Skip actual drive reset and return to the caller. Interpreter only.
-- Optional --var DISC_PTR=0x45ECC (defaults to 0x45ECC; supports 0x45ECC, 0x45EF0, 0x45F08, 0x45F24, 0x45F38).
local mem = PCSX.getMemPtr()
local function word(p, v)
  for i=0,3 do mem[p+i] = math.floor(v / 256^i) % 256 end
end
local ptr = tonumber(DISC_PTR) or 0x45ECC
local lo16 = (ptr + 0xB800) % 65536
L.on_frame(function(n)
  if n == 1003 then
    word(0x1b968c, 0x0c06c5bc) -- jal 801b16f0
    word(0x1b1710, 0x24030001) -- CD state = 1
    word(0x1b1730, 0x0806c5dc) -- jump to the 48-cell line writer at 801b1770
    word(0x1b1734, 0x3c04801f)
    word(0x1b1770, 0x24920000 + lo16) -- addiu s2, a0, lo16
    word(0x1b1840, 0x0806c735) -- j 801b1cd4
    L.log(string.format("CD message forced ptr=0x%X", ptr))
  end
end)
L.on_exec(0x801b17f8, function()
  L.log(string.format("TEXT %06X EXE_%X", 0x200000 + ptr, ptr))
  L.log("CD message drawn")
end)
