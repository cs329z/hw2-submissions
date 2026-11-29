local s = "Hello Lua"
print(#s, s:upper(), s:sub(1, 5), s:sub(-3))
print(s:find("Lua"), s:find("l+"), ("abc"):rep(3, "-"))
print(string.format("%5d|%-5s|%.3f", 42, "ab", math.pi))
