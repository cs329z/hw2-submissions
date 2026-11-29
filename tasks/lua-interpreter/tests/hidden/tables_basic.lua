local t = {1, 2, 3; 4, n = 5, [10] = "ten", [2 + 5] = "seven"}
print(#t, t[3], t.n, t[10], t[7])
local u = {}
u[1] = "a"; u[2] = "b"; u[3] = "c"
print(#u, table.concat(u), table.concat(u, ", ", 2, 3), table.concat({}, "x"))
table.insert(u, "d"); table.insert(u, 2, "X")
print(table.concat(u, " "))
print(table.remove(u, 1), table.remove(u), table.concat(u, " "))
print(table.remove({}), #u)
local k = {}
k[1] = "int"; k[1.0] = "float one"; k["1"] = "string"
print(k[1], k["1"], k[2^53] == nil)
k[2^53] = "big"; print(k[2^53], k[math.tointeger(2^53)])
local nested = {a = {b = {c = "deep"}}}
print(nested.a.b.c, nested["a"]["b"].c)
print(rawlen({1, 2, 3}), rawlen("abcd"), next({}), type(next({5})))
local cnt = 0
for _ in pairs({a = 1, b = 2, c = 3, 4, 5}) do cnt = cnt + 1 end
print(cnt)
local s = {}
for i = 1, 10 do s[i] = i * i end
local acc = {}
for i, v in ipairs(s) do if v % 2 == 0 then acc[#acc + 1] = v end end
print(table.concat(acc, " "))
local ip = {1, 2, nil, 4}
local c2 = 0 for _ in ipairs(ip) do c2 = c2 + 1 end print(c2)
