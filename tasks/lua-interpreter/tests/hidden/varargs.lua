local function f(...) return select("#", ...), ... end
print(f())
print(f(nil, nil))
print(f(1, nil, 3))
local function g(...) local a, b = ... return a, b end
print(g(1), g(1, 2, 3))
print(select(2, "a", "b", "c"), select(-1, "a", "b", "c"), select(-2, "a", "b", "c"))
local function h(...) local t = {...} return #t, t[1], t[#t] end
print(h(4, 5, 6))
local p = table.pack(1, nil, 3)
print(p.n, p[1], p[2], p[3])
local function mr() return 1, 2, 3 end
print(mr(), mr())
print((mr()))
local t = {mr(), mr()}
print(#t)
local t2 = {mr(), (mr())}
print(#t2)
print(table.unpack({1, 2, 3}, 2), table.unpack({1, 2, 3}, 2, 3))
local function sum(...) local s = 0 for i = 1, select("#", ...) do s = s + (select(i, ...)) end return s end
print(sum(1, 2, 3, 4.5))
print(string.format("%d %s", mr()))
