print(5 & 3, 5 | 3, 5 ~ 3, ~5, 1 << 4, 256 >> 4, -1 >> 60, 1 << 63, 1 << 64, 1 >> -2)
print(3.0 & 1, 7.0 | 8, 0xF0 ~ 0xFF, math.mininteger >> 63, -8 >> 1 == 0x7ffffffffffffffc)
print(pcall(function() return 1.5 & 1 end) == false, pcall(function() return "a" | 1 end) == false)
print(math.ult(1, -1), math.ult(-1, 1), 5 // 2 << 1, 1 | 2 ~ 3 & 4)
