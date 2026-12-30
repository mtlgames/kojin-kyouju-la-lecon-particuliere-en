-- Exercise the native CD error window on the next Smalltalk draw.
-- Skip actual drive reset and return to the caller. Interpreter only.
local mem = PCSX.getMemPtr()
local function word(p, v)
  for i=0,3 do mem[p+i] = math.floor(v / 256^i) % 256 end
end
L.on_frame(function(n)
  if n == 1003 then
    word(0x1b968c, 0x0c06c5bc) -- jal 801b16f0
    word(0x1b1710, 0x24030001) -- CD state = 1
    word(0x1b1730, 0x0806c5dc) -- jump to the 48-cell line writer at 801b1770
    word(0x1b1734, 0x3c04801f)
    word(0x1b1770, 0x249216cc) -- s2 = first disc error string
    word(0x1b1840, 0x0806c735) -- j 801b1cd4
    L.log("CD message forced")
  end
end)
L.on_exec(0x801b17f8, function() L.log('CD message drawn') end)
