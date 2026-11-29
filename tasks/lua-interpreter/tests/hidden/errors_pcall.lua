print(pcall(function() return "ok", 2 end))
print(pcall(error, "msg", 0))
local ok, e = pcall(error, {code = 7, msg = "table error"})
print(ok, e.code, e.msg)
print(pcall(error))
print(select("#", pcall(error)))
local function risky(n) if n > 2 then error("too big: " .. n, 0) end return n * 10 end
for i = 1, 4 do print(i, pcall(risky, i)) end
local ok2, e2 = pcall(function()
  local ok3, e3 = pcall(function() error("inner", 0) end)
  error("outer after " .. e3, 0)
end)
print(ok2, e2)
print(pcall(function() local t = nil; return t.x end) == false)
print(pcall(function() return #5 end) == false, pcall(function() return nil .. "x" end) == false)
print(pcall(function() undefinedfunction() end) == false)
print(assert(1, "unused"), select("#", assert(true, 2, 3)))
print(pcall(assert, false, "assert msg"))
print(pcall(assert, nil, {k = 1}) == false)
local mt = {__index = function(t, k) error("no field " .. k, 0) end}
print(pcall(function() return setmetatable({}, mt).foo end))
local function lvl() error(setmetatable({}, {__tostring = function() return "E!" end})) end
local okl, el = pcall(lvl)
print(okl, tostring(el))
print(pcall(pcall, error, "x", 0))
local function f() return pcall(function() error(42) end) end
print(f())
print(type(select(2, pcall(error, 3.5))), select(2, pcall(error, 3.5)))
