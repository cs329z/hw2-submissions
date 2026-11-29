local fs = {}
for i = 1, 3 do fs[i] = function() return i end end
print(fs[1](), fs[2](), fs[3]())
local gs = {}
local j = 0
while j < 3 do j = j + 1; local k = j; gs[j] = function() k = k + 10; return k end end
print(gs[1](), gs[1](), gs[2](), gs[3]())
local function mk()
  local x = 0
  local function get() return x end
  local function inc(d) x = x + (d or 1) end
  return get, inc
end
local get, inc = mk()
inc(); inc(5); print(get())
local function adder(a) return function(b) return function(c) return a + b + c end end end
print(adder(1)(2)(3))
local t = {}
do local shared = 1; t.a = function() shared = shared * 2 return shared end; t.b = function() return shared end end
print(t.a(), t.a(), t.b())
