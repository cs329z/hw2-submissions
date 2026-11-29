local s = "Lua"
print(s:len(), s:upper(), s:rep(2), ("%d-%d"):format(1, 2), ("x"):byte(), #s:rep(3, ", "))
print(("abc"):sub(2):upper(), ("  pad  "):match("^%s*(.-)%s*$"):len(), ("a,b"):gsub(",", ";"))
local mt = getmetatable("")
print(type(mt), mt.__index == string, rawequal(getmetatable("a"), getmetatable("b")))
string.shout = function(str) return str:upper() .. "!" end
print(("hey"):shout())
local n = 42
print(pcall(function() return n:len() end) == false, tostring(12):len(), (12 .. ""):rep(2))
print(#"", ("x"):rep(3):len(), ("abc"):reverse():upper():lower())
