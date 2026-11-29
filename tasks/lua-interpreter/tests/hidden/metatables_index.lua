local base = {greet = function() return "hi" end, v = 1}
local mid = setmetatable({w = 2}, {__index = base})
local obj = setmetatable({}, {__index = mid})
print(obj.v, obj.w, obj.greet(), obj.nothing, rawget(obj, "v"))
local log = {}
local proxy = setmetatable({}, {
  __index = function(t, k) log[#log + 1] = "get " .. tostring(k); return k .. "!" end,
  __newindex = function(t, k, v) log[#log + 1] = "set " .. tostring(k); rawset(t, k, v * 2) end,
})
print(proxy.foo, proxy.bar)
proxy.x = 21
print(proxy.x, rawget(proxy, "x"))
proxy.x = 1
print(proxy.x, table.concat(log, ","))
local store = {}
local t = setmetatable({}, {__newindex = store})
t.a = 5
print(rawget(t, "a"), store.a)
local ro = setmetatable({}, {__index = {k = "v"}, __newindex = function() error("read-only", 0) end})
print(pcall(function() ro.k = 1 end))
print(getmetatable(setmetatable({}, {__metatable = "locked"})))
print(pcall(setmetatable, setmetatable({}, {__metatable = 1}), {}) == false)
print(getmetatable("abc").__index == string, getmetatable({}) == nil)
local defaults = setmetatable({}, {__index = function(_, k) return 0 end})
defaults.a = defaults.a + 1; defaults.b = defaults.b + 5
print(defaults.a, defaults.b, defaults.c)
