"""Writes the example and hidden Lua scripts for this task (task-author tool).

    python3 tests/make_scripts.py /path/to/lua5.4

Expected outputs are produced by running the real PUC-Rio Lua 5.4 interpreter
on each script.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent

EXAMPLES = {
"hello": r'''
print("hello, world")
print(1, 2.5, "three", nil, true)
io.write("no newline", " ", 42, "\n")
''',
"fib": r'''
local function fib(n) if n < 2 then return n end return fib(n - 1) + fib(n - 2) end
for i = 0, 15 do io.write(fib(i), " ") end
print()
''',
"closures": r'''
local function counter()
  local n = 0
  return function() n = n + 1; return n end
end
local c1, c2 = counter(), counter()
print(c1(), c1(), c2(), c1())
''',
"tables": r'''
local t = {10, 20, 30, x = "a", ["y z"] = "b"}
t[#t + 1] = 40
print(#t, t[1], t[4], t.x, t["y z"])
table.insert(t, 1, 5)
print(table.concat(t, ","))
print(table.remove(t), table.concat(t, ","))
''',
"numbers": r'''
print(7 // 2, 7 / 2, 7 % 3, 2^10, 10 // 3.0)
print(1e15, 1e16, 0.1 + 0.2, 100 / 2)
print(math.maxinteger, math.type(1), math.type(1.0), math.type("1"))
''',
"strings": r'''
local s = "Hello Lua"
print(#s, s:upper(), s:sub(1, 5), s:sub(-3))
print(s:find("Lua"), s:find("l+"), ("abc"):rep(3, "-"))
print(string.format("%5d|%-5s|%.3f", 42, "ab", math.pi))
''',
"patterns": r'''
print(string.match("key = value", "(%w+)%s*=%s*(%w+)"))
print(string.gsub("hello world", "o", "0"))
for w in string.gmatch("one two three", "%a+") do io.write("[", w, "]") end
print()
''',
"metatables": r'''
local V = {}
V.__index = V
V.__add = function(a, b) return setmetatable({x = a.x + b.x}, V) end
V.__tostring = function(v) return "V(" .. v.x .. ")" end
local a, b = setmetatable({x = 1}, V), setmetatable({x = 2}, V)
print(tostring(a + b))
''',
"coroutines": r'''
local co = coroutine.create(function(a, b)
  local c = coroutine.yield(a + b)
  return c * 2
end)
print(coroutine.resume(co, 1, 2))
print(coroutine.status(co))
print(coroutine.resume(co, 10))
print(coroutine.status(co))
''',
"errors": r'''
local ok, err = pcall(function() error({code = 42}) end)
print(ok, type(err), err.code)
print(pcall(error, "plain", 0))
print(select("#", pcall(function() return 1, 2, 3 end)))
''',
}

HIDDEN = {
"arith_int_float": r'''
print(3 + 4, 3 + 4.0, 10 - 2.5, 6 * 7, 6 * 7.0)
print(7 // 2, -7 // 2, 7 // -2, -7 // -2, 7.5 // 2, -7.5 // 2)
print(7 % 3, -7 % 3, 7 % -3, -7 % -3, 5.5 % 2, -5.5 % 2, 5 % -2.5)
print(1 / 2, 4 / 2, 2 ^ 0.5, 2 ^ -1, (-8) ^ (1 / 3) ~= (-8) ^ (1 / 3))
print(math.maxinteger + 1 == math.mininteger, math.mininteger - 1 == math.maxinteger)
print(math.maxinteger * 2, math.mininteger // -1)
print(1 / 0, -1 / 0, 1 // 0.0, -1 % math.huge)
print(0.0 == -0.0, 3 == 3.0, math.type(3 // 1), math.type(3.0 // 1))
print(pcall(function() return 1 // 0 end) == false, pcall(function() return 1 % 0 end) == false)
print(2^53 == 2^53 + 1, math.maxinteger + 0.0 == 2^63, math.maxinteger < 2^63)
print(1 < 1.5, 2 > 1.5, -1 <= -1.0, 2^63 > math.maxinteger, -2^63 == math.mininteger)
''',
"number_formatting": r'''
local xs = {1.0, -0.0, 0.1, 1/3, 2/3, 100.0, 1e14, 1e15, 1e16, 123456789012345.0,
            1234567890123456.0, 1e100, 1e-5, 0.00001234, 5e-324, 1.7976931348623157e308,
            2^63, -2^63, 3.14159265358979, 12345.678, 255 / 5, 1e300 * 1e10, -1e300 * 1e10}
for i, x in ipairs(xs) do io.write(tostring(x), i % 6 == 0 and "\n" or " ") end
print()
print(10 // 1, 10.0, -7.25, 2^31, 2^31 | 0, 1e3 // 1)
print(9007199254740993, 0xFF, 0x7fffffffffffffff, 0xffffffffffffffff, 18446744073709551615)
print(1 .. "", 1.0 .. "", -0.0 .. "|", 1e15 .. "", 2^24 .. "")
''',
"string_number_coercion": r'''
print("10" + 1, "3.0" + 1, " 0x10 " + 0, "1e2" * 1, "-5" // 2, 10 .. 20)
print(math.type("10" + 1), math.type("10" * 1.0), "2" ^ "3")
print(tonumber("  42  "), tonumber("0x1A"), tonumber("1e3"), tonumber(".5"), tonumber("5."))
print(tonumber("ff", 16), tonumber("777", 8), tonumber("zz", 36), tonumber("102", 2), tonumber("-101", 2))
print(tonumber(""), tonumber("abc"), tonumber("1 2"), tonumber("0x"), tonumber(nil))
print(tonumber(12), tonumber(1.5), tonumber("  -0x10  "), tonumber("1e"), tonumber("inf"))
print(pcall(function() return "abc" + 1 end) == false, pcall(function() return {} .. "" end) == false)
print("10" == 10, "abc" < "abd", "Z" < "a", "" < "a", "10" < "9")
print(pcall(function() return 1 < "2" end) == false)
''',
"bitwise": r'''
print(5 & 3, 5 | 3, 5 ~ 3, ~5, 1 << 4, 256 >> 4, -1 >> 60, 1 << 63, 1 << 64, 1 >> -2)
print(3.0 & 1, 7.0 | 8, 0xF0 ~ 0xFF, math.mininteger >> 63, -8 >> 1 == 0x7ffffffffffffffc)
print(pcall(function() return 1.5 & 1 end) == false, pcall(function() return "a" | 1 end) == false)
print(math.ult(1, -1), math.ult(-1, 1), 5 // 2 << 1, 1 | 2 ~ 3 & 4)
''',
"closures_upvalues": r'''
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
''',
"varargs": r'''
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
''',
"tables_basic": r'''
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
''',
"table_sort": r'''
local t = {5, 2, 8, 1, 9, 3, 7, 4, 6, 10}
table.sort(t) print(table.concat(t, " "))
table.sort(t, function(a, b) return a > b end) print(table.concat(t, " "))
local words = {"banana", "Apple", "cherry", "apple", "Banana", "date"}
table.sort(words) print(table.concat(words, " "))
table.sort(words, function(a, b) return a:lower() < b:lower() or (a:lower() == b:lower() and a < b) end)
print(table.concat(words, " "))
local people = {{n = "ann", a = 31}, {n = "bob", a = 25}, {n = "cy", a = 40}, {n = "di", a = 25.5}}
table.sort(people, function(x, y) return x.a < y.a end)
for _, p in ipairs(people) do io.write(p.n, ":", p.a, " ") end print()
local big = {}
for i = 1, 200 do big[i] = (i * 7919) % 211 end
table.sort(big)
local ok = true
for i = 2, #big do if big[i - 1] > big[i] then ok = false end end
print(ok, big[1], big[200], #big)
local mixed = {3, 1.5, 2, -1, 2.25}
table.sort(mixed) print(table.concat(mixed, " "))
print(pcall(table.sort, {1, "x", 2}) == false)
''',
"metatables_index": r'''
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
''',
"metatables_ops": r'''
local mt = {}
local function new(x) return setmetatable({x = x}, mt) end
mt.__add = function(a, b) return new((type(a) == "table" and a.x or a) + (type(b) == "table" and b.x or b)) end
mt.__sub = function(a, b) return new(a.x - b.x) end
mt.__mul = function(a, b) return new(a.x * (type(b) == "table" and b.x or b)) end
mt.__div = function(a, b) return new(a.x / b.x) end
mt.__mod = function(a, b) return new(a.x % b.x) end
mt.__pow = function(a, b) return new(a.x ^ b) end
mt.__unm = function(a) return new(-a.x) end
mt.__idiv = function(a, b) return new(a.x // b.x) end
mt.__band = function(a, b) return new(a.x & b.x) end
mt.__shl = function(a, n) return new(a.x << n) end
mt.__bnot = function(a) return new(~a.x) end
mt.__concat = function(a, b)
  local sa = type(a) == "table" and "<" .. a.x .. ">" or tostring(a)
  local sb = type(b) == "table" and "<" .. b.x .. ">" or tostring(b)
  return sa .. sb
end
mt.__len = function(a) return a.x * 10 end
mt.__eq = function(a, b) return a.x == b.x end
mt.__lt = function(a, b) return a.x < b.x end
mt.__le = function(a, b) return a.x <= b.x end
mt.__call = function(self, y, z) return self.x + y + (z or 0) end
mt.__tostring = function(a) return "N[" .. tostring(a.x) .. "]" end
local a, b = new(6), new(4)
print(tostring(a + b), tostring(a + 1), tostring(2 + a), tostring(a - b), tostring(a * b), tostring(a * 3))
print(tostring(a / b), tostring(a % b), tostring(a ^ 2), tostring(-a), tostring(a // b))
print(tostring(a & b), tostring(a << 2), tostring(~a))
print(a .. b, a .. "!", "!" .. b, 1 .. a, #a)
print(a == b, a == new(6), a ~= new(6), a < b, a <= b, a > b, a >= new(6))
print(a(1), a(1, 2), rawequal(a, new(6)), rawequal(a, a))
local seen = setmetatable({}, {__tostring = function() return "custom!" end})
print(tostring(seen), string.format("%s|", seen))
local onlylt = {__lt = function(x, y) return x.v < y.v end}
local p1, p2 = setmetatable({v = 1}, onlylt), setmetatable({v = 2}, onlylt)
print(p1 < p2, p2 > p1, (pcall(function() return p1 <= p2 end)))
local named = setmetatable({}, {__name = "MyType", __tostring = function(s) return getmetatable(s).__name end})
print(tostring(named))
''',
"oop_inheritance": r'''
local Animal = {}
Animal.__index = Animal
function Animal.new(name, sound)
  local self = setmetatable({}, Animal)
  self.name, self.sound = name, sound
  return self
end
function Animal:speak() return self.name .. " says " .. self.sound end
function Animal:kind() return "animal" end
local Dog = setmetatable({}, {__index = Animal})
Dog.__index = Dog
function Dog.new(name)
  local self = Animal.new(name, "woof")
  return setmetatable(self, Dog)
end
function Dog:kind() return "dog (" .. Animal.kind(self) .. ")" end
function Dog:fetch(n) n = n or 1 return string.rep("ball ", n) end
local a, d = Animal.new("cat", "meow"), Dog.new("rex")
print(a:speak(), a:kind())
print(d:speak(), d:kind(), d:fetch(2))
print(getmetatable(d) == Dog, getmetatable(Dog).__index == Animal, d.fetch ~= nil, a.fetch)
local Stack = {}
Stack.__index = Stack
Stack.__len = function(s) return #s.items end
function Stack.new() return setmetatable({items = {}}, Stack) end
function Stack:push(...) for _, v in ipairs({...}) do self.items[#self.items + 1] = v end return self end
function Stack:pop() return table.remove(self.items) end
local s = Stack.new():push(1, 2, 3):push(4)
print(#s, s:pop(), s:pop(), #s)
local Account = {balance = 0}
Account.__index = Account
function Account:deposit(v) self.balance = self.balance + v end
local acc = setmetatable({}, Account)
acc:deposit(100); acc:deposit(50.5)
print(acc.balance, Account.balance, rawget(acc, "balance"))
''',
"pattern_find": r'''
local s = "the quick brown fox jumps over the lazy dog"
print(s:find("the"), s:find("the", 2), s:find("the", -8), s:find("cat"))
print(s:find("q%a+"), s:find("%s"), s:find("o", 1, true), s:find(".", 1, true))
print(("a.b.c"):find(".", 2, true), ("a+b"):find("+", 1, true), ("a+b"):find("%+"))
print(s:find("(%a+) (%a+)$"))
print(("hello"):find(""), ("hello"):find("", 10), ("hello"):find("", 6), ("hello"):find("l*"))
print(("  trim  "):find("^%s*(.-)%s*$"))
print(("[tag]"):find("%[(.-)%]"), ("x=1, y=22"):find("(%a)=(%d+)", 4))
print(("abc"):find("b", -1), ("abc"):find("b", -10), ("abc"):find("c", 100))
print(string.find("aaa", "a-"), string.find("aaa", "a-$"), string.find("aaab", "a+b"))
''',
"pattern_match": r'''
print(string.match("2024-03-15", "(%d+)-(%d+)-(%d+)"))
print(string.match("  hello  ", "^%s*(.-)%s*$") .. "|")
print(string.match("key=val", "()(%w+)()"))
print(string.match("f(a(b)c)d", "%b()"), string.match("[[x]][y]", "%b[]"))
print(string.match("THE (quick) fox", "%f[%a]%a+"), string.match("hello world", "%f[%w]%w+$"))
print(string.match("abcabc", "(a)(b)c%1%2"), string.match("xyzzy", "(z)%1"))
print(string.match("hello", "h(.)"), string.match("hello", ".-(l+)"), string.match("hello", "x"))
print(string.match("123abc", "^%d+"), string.match("abc123", "^%d+"), string.match("v1.2.3", "v(%d+)%.(%d+)%.(%d+)"))
print(string.match("hello world", "%u"), string.match("Hello World", "%u%l+"), string.match("a1_B2", "[%w_]+"))
print(string.match("x = 10", "[^=]+"), string.match("tab\there", "%c"), string.match("a,b;c", "[,;]"))
print(string.match("[a-z]", "%[(.-)%]"), string.match("50%", "%d+%%"), string.match("--x--", "%-%-(%a)"))
print(string.match("hello", "(h)(e)(l)(l)(o)"))
print(string.match("aXb", "a(%u?)b"), string.match("ab", "a(%u?)b"), string.match("caaat", "ca*t"), string.match("cat", "cx?a+t"))
print(string.match("hello", "()ll()"), string.match("hello", "%a+", 3), string.match("hello", "^l", 3))
print(string.match("  42  ", "^%s*([%+%-]?%d+)%s*$"), string.match(" -7", "^%s*([%+%-]?%d+)%s*$"))
local fc = 0 for _ in ("THE (quick) fox"):gmatch("%f[%a]") do fc = fc + 1 end
print(fc, (("hello big world"):gsub("%f[%w]%w", string.upper)), (("x.y.z"):gsub("%f[%a]", "<")))
print(string.match("\195\161b", "b"), string.match("a.b", "%."), string.match("x", "[%a%d]"), string.match("]", "[]]"))
''',
"gsub": r'''
print(string.gsub("hello world", "o", "0"))
print(string.gsub("hello world", "o", "0", 1))
print(string.gsub("hello world", "(%w+)", "<%1>"))
print(string.gsub("hello world", "%w+", "%0 %0"))
print(string.gsub("abc", "", "-"))
print(string.gsub("hello", "l+", function(s) return "[" .. #s .. "]" end))
print(string.gsub("$name is $age", "%$(%w+)", {name = "Ann", age = 31}))
print(string.gsub("$a $b $c", "%$(%w+)", {a = "x", b = false}))
print(string.gsub("one two", "(%w+)", function(w) if w == "one" then return nil end return w:upper() end))
print(string.gsub("100%", "%%", "%%%%"))
print(string.gsub("a,b,,c", ",", ";"))
print(string.gsub("  trim me  ", "^%s+", ""))
print(string.gsub("CamelCaseString", "(%u)", function(c) return "_" .. c:lower() end))
print(string.gsub("x=1 y=2", "(%w)=(%w)", "%2=%1"))
print(string.gsub("abc", ".", {a = 1, b = 2.5}))
print(string.gsub("hello world", "o", "0", 0))
print((string.gsub("aaa", "a*", "-")))
print(pcall(string.gsub, "abc", "(a)", "%2") == false)
''',
"gmatch": r'''
for k, v in string.gmatch("a=1, b=2, c=3", "(%w+)=(%w+)") do io.write(k, "->", v, " ") end print()
local words = {}
for w in ("The rain in Spain"):gmatch("%a+") do words[#words + 1] = w:lower() end
print(table.concat(words, "|"))
local nums = {}
for n in ("1, -2, 3.5, 40"):gmatch("[%-]?[%d%.]+") do nums[#nums + 1] = tonumber(n) end
print(#nums, nums[2], nums[3], nums[4] * 2)
for pos in ("abcabc"):gmatch("()b") do io.write(pos, " ") end print()
local c = 0 for _ in ("aaa"):gmatch("") do c = c + 1 end print(c)
local it = ("x y z"):gmatch("%a")
print(it(), it(), it(), it())
for a, b in ("ab cd ef"):gmatch("(%a)(%a)") do io.write(b, a) end print()
''',
"string_format": r'''
print(string.format("%d %i %5d %-5d| %05d %+d % d", 42, -3, 42, 42, 42, 42, 42))
print(string.format("%x %X %#x %o %#o %c%c%c", 255, 255, 255, 8, 8, 76, 117, 97))
print(string.format("%f %.2f %10.3f %-10.1f| %e %.3E", 3.14159, 2.675, -1.5, 2.25, 12345.678, 0.000123))
print(string.format("%g %g %g %g %g %G", 100000, 1000000, 0.0001, 0.00001, 1e20, 1e-20))
print(string.format("%.3g %10.4g| %#g %g %g", 3.14159, 2.5, 1.0, 2^63, -0.0))
print(string.format("%s %s %s %s %s", nil, true, 12, 1.5, "str"))
print(string.format("%10s|%-10s|%.2s", "right", "left", "truncate"))
print(string.format("%q", 'a "quoted"\nline\\ \0 end'))
print(string.format("%q %q", 42, -7))
print(string.format("%5.1s|%%|%3c|", "abc", 65))
print(string.format("%d", 3.0), pcall(string.format, "%d", 3.5) == false)
print(string.format("%a %a", 1.0, 0.5), string.format("%.0f %.0f %.0f", 0.5, 1.5, 2.5))
print(("%s=%d"):format("x", 7), string.format("[%s]", string.format("%5.2f", 1/3)))
print(string.format("%-+8.3f|%08.3f|% .2e", 3.14159, -3.14159, 12345.6789))
''',
"string_functions": r'''
local s = "Hello, World"
print(#s, s:len(), s:sub(1, 5), s:sub(-5), s:sub(-5, -2), s:sub(8), s:sub(0), s:sub(5, 2) == "", s:sub(-100, 3))
print(s:upper(), s:lower(), s:reverse(), ("ab"):rep(3), ("ab"):rep(3, ","), ("x"):rep(0), ("x"):rep(-1) == "")
print(s:byte(), s:byte(1, 3), s:byte(-1), string.char(72, 105, 33), string.char())
print(("abc"):byte(10), select("#", ("abc"):byte(10)), ("\65\066\x43\u{44}"):byte(1, -1))
print(("%d items"):format(3), #"\n\t\\", ("a\0b"):len(), "tab:\t|")
print(string.len(""), ("x"):sub(2), string.upper("mIxEd 123"), string.rep("ab", 2, ""))
local long = [[
first line
second "line"]]
print(long, #long)
print([==[with ]] inside]==], "esc\"aped\'", 'single "q"', "a\z
       b", "line\
break")
print("\x41\x42", "\u{48}\u{49}", "\49\50\51", "\104\105")
''',
"coroutines_basic": r'''
local co = coroutine.create(function(a, b)
  print("start", a, b)
  local c, d = coroutine.yield(a + b, a - b)
  print("got", c, d)
  local e = coroutine.yield(c * d)
  return "done", e
end)
print(coroutine.status(co))
print(coroutine.resume(co, 5, 3))
print(coroutine.status(co))
print(coroutine.resume(co, 2, 4))
print(coroutine.resume(co, "last"))
print(coroutine.status(co))
local ok, msg = coroutine.resume(co)
print(ok, type(msg))
local function gen(n) return coroutine.create(function() for i = 1, n do coroutine.yield(i) end end) end
local g = gen(3)
while true do
  local ok2, v = coroutine.resume(g)
  if not v then break end
  io.write(v, " ")
end
print(coroutine.status(g))
local outer
outer = coroutine.create(function()
  local inner = coroutine.create(function()
    print("inner sees outer as", coroutine.status(outer))
    coroutine.yield()
  end)
  coroutine.resume(inner)
  print("inner now", coroutine.status(inner))
end)
coroutine.resume(outer)
print(coroutine.isyieldable(), select(2, coroutine.running()))
''',
"coroutines_wrap": r'''
local function range(n, step)
  return coroutine.wrap(function() for i = 1, n, step or 1 do coroutine.yield(i) end end)
end
for i in range(10, 3) do io.write(i, " ") end print()
local function permgen(a, n)
  n = n or #a
  if n <= 1 then coroutine.yield(a) else
    for i = 1, n do
      a[n], a[i] = a[i], a[n]
      permgen(a, n - 1)
      a[n], a[i] = a[i], a[n]
    end
  end
end
local function permutations(a) return coroutine.wrap(function() permgen(a) end) end
local out = {}
for p in permutations({1, 2, 3}) do out[#out + 1] = table.concat(p) end
print(table.concat(out, " "))
local co = coroutine.wrap(function(...)
  print("args", ...)
  print("yielded back", coroutine.yield(1, 2))
  print(coroutine.isyieldable())
  return "end"
end)
print(co("a", "b"))
print(co("c"))
local guarded = coroutine.create(function()
  local ok, v = pcall(function()
    local x = coroutine.yield("inside pcall")
    error({reason = x})
  end)
  coroutine.yield(ok, v.reason)
  return "finished"
end)
print(coroutine.resume(guarded))
print(coroutine.resume(guarded, "boom"))
print(coroutine.resume(guarded))
local bad = coroutine.wrap(function() error({tag = "E"}) end)
local ok, e = pcall(bad)
print(ok, e.tag)
local co2 = coroutine.create(function() local _, isMain = coroutine.running() return isMain end)
print(coroutine.resume(co2))
''',
"errors_pcall": r'''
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
''',
"numeric_for": r'''
for i = 1, 3 do io.write(i, " ") end print()
for i = 3, 1, -1 do io.write(i, " ") end print()
for i = 1, 0 do io.write("never") end print("empty")
for i = 1.0, 2 do io.write(i, " ") end print()
for i = 0, 1, 0.25 do io.write(i, " ") end print()
for i = 1, 2, 0.5 do io.write(math.type(i), " ") end print()
for i = 10, 1, -3 do io.write(i, " ") end print()
for i = math.maxinteger - 2, math.maxinteger do io.write(i, " ") end print()
for i = math.mininteger, math.mininteger + 2 do io.write(i, " ") end print()
for i = 1, 3 do local j = i; i = i * 10; io.write(i, ":", j, " ") end print()
print(pcall(function() for i = 1, 10, 0 do end end) == false)
local n = 0 for i = 1, 3.5 do n = n + 1 end print(n)
local m = 0 for i = 3, 1 do m = m + 1 end print(m)
for i = -1, -3, -1 do io.write(i, " ") end print()
for i = 1, 3 do for j = 1, 3 do if j == 2 then break end io.write(i, j, " ") end end print()
''',
"generic_for_iterators": r'''
local function iter(t, i) i = i + 1 if t[i] then return i, t[i] end end
for i, v in iter, {"a", "b", "c"}, 0 do io.write(i, v, " ") end print()
local function values(t) local i = 0 return function() i = i + 1 return t[i] end end
for v in values({10, 20, 30}) do io.write(v, " ") end print()
local t = {z = 1, a = 2, m = 3}
local keys = {}
for k in pairs(t) do keys[#keys + 1] = k end
table.sort(keys) print(table.concat(keys, ","))
local k, v = next(t) ; print(type(k), type(v))
local total = 0 for k2, v2 in next, {5, 6, 7} do total = total + k2 * v2 end print(total)
local function chars(s) return function(st, i) i = i + 1 if i <= #st then return i, st:sub(i, i) end end, s, 0 end
for i, c in chars("hey") do io.write(i, c) end print()
local function fibs(n)
  local a, b, i = 0, 1, 0
  return function() i = i + 1 if i <= n then a, b = b, a + b return i, a end end
end
for i, f in fibs(10) do io.write(f, " ") end print()
local seq = {}
for i = 1, 5 do seq[i] = i end
local removed = {}
for i, x in ipairs(seq) do if x % 2 == 0 then removed[#removed + 1] = x end end
print(table.concat(removed, " "))
''',
"control_flow": r'''
local i = 0
repeat local j = i; i = i + 1 until j >= 3
print(i)
local n = 0
while true do n = n + 1 if n > 5 then break end end
print(n)
local function classify(x)
  if x < 0 then return "neg" elseif x == 0 then return "zero" elseif x < 10 then return "small" else return "big" end
end
print(classify(-5), classify(0), classify(5), classify(50))
print(nil and 1, false or "x", 1 and 2, nil or false, false and nil, 0 and "zero is true", "" or "empty")
print(not nil, not 0, not not "x", 1 == 1 and "eq" or "ne")
local x = 10
do local x = 20; print(x) end
print(x)
local a, b, c = (function() return 1, 2 end)()
print(a, b, c)
local p, q = 1
print(p, q)
local t = {}
t.x, t.y = 1, 2, 3
print(t.x, t.y)
local s1, s2 = 1, 2
s1, s2 = s2, s1
print(s1, s2)
local idx = 1
local arr = {}
idx, arr[idx] = idx + 1, "first"
print(idx, arr[1], arr[2])
local function early(v) if v then return "early" end return "late" end
print(early(true), early(false))
local count = 0
for i = 1, 10 do
  if i % 2 == 0 then goto_continue_marker = true else count = count + i end
end
print(count)
''',
"operators_precedence": r'''
print(-2 ^ 2, 2 ^ 3 ^ 2, -2 ^ -2, (-2) ^ 2)
print(1 + 2 * 3 - 4 / 2, (1 + 2) * 3, 7 // 2 * 2 + 7 % 2)
print("a" .. "b" .. "c" == "abc", 1 .. 2 .. 3, "x" .. 1 + 2)
print(1 < 2 == true, not 1 == 2, not (1 == 2), #"abc" + 1, -#"ab")
print(2 ^ -1 * 4, - - 3, - -3, ~ ~ 5, not not nil)
print(1 << 2 + 1, 1 + 1 << 2, 6 & 3 | 8, 5 ~ 1 & 3, 3 | 4 == 7)
print(true and false or "default", nil and nil or "fallback", 1 or error("not evaluated"))
print("10" + 5 .. "", 2 * "3" .. "!", 10 - -2)
local t = {f = function() return 2 end}
print(t.f() ^ 2, -t.f(), #{1, 2, 3} * 2)
print(3 % -2, -3 % 2, 3.5 % -2, -2 ^ 0.5 < 0)
''',
"math_library": r'''
print(math.floor(3.7), math.floor(-3.7), math.ceil(3.2), math.ceil(-3.2), math.floor(5), math.type(math.floor(2.5)))
print(math.abs(-5), math.abs(-5.5), math.abs(math.mininteger) == math.mininteger, math.max(1, 5, 3), math.min(4, -1.5, 2))
print(math.max(2, 2.0), math.type(math.max(1, 2.0)), math.fmod(7, 3), math.fmod(-7, 3), math.fmod(7, -3), math.fmod(7.5, 2))
print(math.modf(3.7), math.modf(-3.7), math.modf(5), math.modf(math.huge))
print(math.sqrt(16), math.sqrt(2), math.exp(0), math.log(1), math.log(8, 2), math.log(100, 10), math.log(27, 3))
print(math.tointeger(5.0), math.tointeger(5.5), math.tointeger("8"), math.tointeger(2^53))
print(math.huge, -math.huge, math.pi, math.maxinteger, math.mininteger)
print(math.sin(0), math.cos(0), math.floor(math.sin(math.pi / 2) * 1000 + 0.5), string.format("%.4f", math.tan(1)))
print(math.ult(1, 2), math.ult(-1, 2), math.type(nil), math.type("x"), pcall(math.floor, "x") == false)
print(math.floor(-0.0), 1 / math.floor(-0.5), math.ceil(-0.5), 3 // 0.5)
print(pcall(math.fmod, 1, 0) == false, math.fmod(1, 0.0) ~= math.fmod(1, 0.0), math.fmod(-6, 2))
''',
"recursion_deep": r'''
local function depth(n) if n == 0 then return 0 end return 1 + depth(n - 1) end
print(depth(180))
local function ack(m, n)
  if m == 0 then return n + 1 elseif n == 0 then return ack(m - 1, 1) else return ack(m - 1, ack(m, n - 1)) end
end
print(ack(2, 3))
local is_even, is_odd
function is_even(n) if n == 0 then return true end return is_odd(n - 1) end
function is_odd(n) if n == 0 then return false end return is_even(n - 1) end
print(is_even(100), is_odd(77))
local function hanoi(n, a, b, c, moves) if n == 0 then return moves end
  moves = hanoi(n - 1, a, c, b, moves); moves = moves + 1; return hanoi(n - 1, c, b, a, moves) end
print(hanoi(10, "A", "B", "C", 0))
local memo = {}
local function f(n) if n <= 2 then return 1 end if memo[n] then return memo[n] end local v = f(n - 1) + f(n - 2) memo[n] = v return v end
print(f(90))
local function sum_list(t, i) i = i or 1 if i > #t then return 0 end return t[i] + sum_list(t, i + 1) end
local big = {} for i = 1, 150 do big[i] = i end
print(sum_list(big))
''',
"program_json": r'''
local function encode(v, indent)
  local t = type(v)
  if t == "nil" then return "null"
  elseif t == "boolean" then return tostring(v)
  elseif t == "number" then
    if math.type(v) == "integer" then return tostring(v) end
    return string.format("%.14g", v)
  elseif t == "string" then
    return '"' .. v:gsub('[%c"\\]', function(c)
      local map = {['"'] = '\\"', ["\\"] = "\\\\", ["\n"] = "\\n", ["\t"] = "\\t"}
      return map[c] or string.format("\\u%04x", c:byte())
    end) .. '"'
  elseif t == "table" then
    if #v > 0 or next(v) == nil then
      local parts = {}
      for i, x in ipairs(v) do parts[i] = encode(x) end
      return "[" .. table.concat(parts, ",") .. "]"
    end
    local keys = {}
    for k in pairs(v) do keys[#keys + 1] = tostring(k) end
    table.sort(keys)
    local parts = {}
    for _, k in ipairs(keys) do parts[#parts + 1] = encode(k) .. ":" .. encode(v[k]) end
    return "{" .. table.concat(parts, ",") .. "}"
  end
  error("cannot encode " .. t, 0)
end
local function decode(s)
  local pos = 1
  local function ws() pos = s:find("%S", pos) or #s + 1 end
  local value
  local function str()
    local out = {}
    pos = pos + 1
    while true do
      local c = s:sub(pos, pos)
      if c == '"' then pos = pos + 1 break end
      if c == "\\" then
        local n = s:sub(pos + 1, pos + 1)
        local esc = {n = "\n", t = "\t", ['"'] = '"', ["\\"] = "\\", ["/"] = "/"}
        if n == "u" then out[#out + 1] = string.char(tonumber(s:sub(pos + 2, pos + 5), 16)); pos = pos + 6
        else out[#out + 1] = esc[n]; pos = pos + 2 end
      else out[#out + 1] = c; pos = pos + 1 end
    end
    return table.concat(out)
  end
  function value()
    ws()
    local c = s:sub(pos, pos)
    if c == "{" then
      local obj = {} pos = pos + 1 ws()
      if s:sub(pos, pos) == "}" then pos = pos + 1 return obj end
      while true do
        ws() local k = str() ws() pos = pos + 1
        obj[k] = value() ws()
        local sep = s:sub(pos, pos) pos = pos + 1
        if sep == "}" then return obj end
      end
    elseif c == "[" then
      local arr = {} pos = pos + 1 ws()
      if s:sub(pos, pos) == "]" then pos = pos + 1 return arr end
      while true do
        arr[#arr + 1] = value() ws()
        local sep = s:sub(pos, pos) pos = pos + 1
        if sep == "]" then return arr end
      end
    elseif c == '"' then return str()
    elseif s:find("^true", pos) then pos = pos + 4 return true
    elseif s:find("^false", pos) then pos = pos + 5 return false
    elseif s:find("^null", pos) then pos = pos + 4 return nil
    else
      local num = s:match("^-?%d+%.?%d*[eE]?[-+]?%d*", pos)
      pos = pos + #num
      return math.tointeger(tonumber(num)) or tonumber(num)
    end
  end
  return value()
end
local doc = {name = "widget", tags = {"a", "b\n\"c\""}, price = 12.5, qty = 3, ok = true,
             nested = {deep = {list = {1, 2.25, -3e-5}}, empty = {}}}
local text = encode(doc)
print(text)
local back = decode(text)
print(back.name, back.tags[2], back.price, back.qty, back.ok, back.nested.deep.list[3], #back.nested.empty)
print(encode(decode('{"x": [1, 2, {"y": null, "z": "\\u0041"}], "w": -0.5e2}')))
print(pcall(encode, {f = print}))
''',
"program_bigint": r'''
local BASE, WIDTH = 10000000, 7
local Big = {}
Big.__index = Big
local function norm(d) while #d > 1 and d[#d] == 0 do d[#d] = nil end return d end
function Big.from(n) local d = {} if n == 0 then d[1] = 0 end while n > 0 do d[#d + 1] = n % BASE; n = n // BASE end return setmetatable(d, Big) end
function Big.__add(a, b)
  local r, carry = {}, 0
  for i = 1, math.max(#a, #b) do
    local s = (a[i] or 0) + (b[i] or 0) + carry
    r[i] = s % BASE; carry = s // BASE
  end
  if carry > 0 then r[#r + 1] = carry end
  return setmetatable(r, Big)
end
function Big.__mul(a, b)
  local r = {}
  for i = 1, #a + #b do r[i] = 0 end
  for i = 1, #a do
    local carry = 0
    for j = 1, #b do
      local cur = r[i + j - 1] + a[i] * b[j] + carry
      r[i + j - 1] = cur % BASE; carry = cur // BASE
    end
    local k = i + #b
    while carry > 0 do local cur = r[k] + carry; r[k] = cur % BASE; carry = cur // BASE; k = k + 1 end
  end
  return setmetatable(norm(r), Big)
end
function Big.__tostring(a)
  local parts = {tostring(a[#a])}
  for i = #a - 1, 1, -1 do parts[#parts + 1] = string.format("%0" .. WIDTH .. "d", a[i]) end
  return table.concat(parts)
end
function Big.__eq(a, b) return tostring(a) == tostring(b) end
local f = Big.from(1)
for i = 2, 60 do f = f * Big.from(i) end
print(tostring(f))
local a, b = Big.from(0), Big.from(1)
for i = 1, 200 do a, b = b, a + b end
print(tostring(a), #tostring(a))
print(Big.from(12345678901) * Big.from(98765432109) == Big.from(1219326311248285321112635269), tostring(Big.from(0) * Big.from(5)))
local p = Big.from(2) local r = Big.from(1)
for i = 1, 128 do r = r * p end
print(tostring(r))
''',
"program_wordfreq": r'''
local text = [[
It was the best of times, it was the worst of times, it was the age of wisdom,
it was the age of foolishness, it was the epoch of belief, it was the epoch of
incredulity, it was the season of Light, it was the season of Darkness...
]]
local freq, order = {}, {}
for word in text:lower():gmatch("%a+") do
  if not freq[word] then freq[word] = 0; order[#order + 1] = word end
  freq[word] = freq[word] + 1
end
table.sort(order, function(a, b) if freq[a] ~= freq[b] then return freq[a] > freq[b] end return a < b end)
for i = 1, 8 do io.write(string.format("%-8s %2d\n", order[i], freq[order[i]])) end
local lines = 0
for line in text:gmatch("[^\n]+") do lines = lines + 1 end
local caps = {}
for cap in text:gmatch("%f[%a]%u%l*") do caps[#caps + 1] = cap end
print(lines, #order, table.concat(caps, ","))
local title = text:sub(1, 30):gsub("(%a)(%a*)", function(a, b) return a:upper() .. b end)
print(title)
local csv = "name,age,city\nann,31,Paris\nbob,,Rome\n"
for row in csv:gmatch("([^\n]*)\n") do
  local fields = {}
  for field in (row .. ","):gmatch("([^,]*),") do fields[#fields + 1] = field == "" and "<empty>" or field end
  print(#fields, table.concat(fields, " | "))
end
''',
"program_pipeline": r'''
local function producer(items)
  return coroutine.create(function() for _, it in ipairs(items) do coroutine.yield(it) end return nil end)
end
local function filter(src, pred)
  return coroutine.create(function()
    while true do
      local ok, v = coroutine.resume(src)
      if not v then return nil end
      if pred(v) then coroutine.yield(v) end
    end
  end)
end
local function map(src, fn)
  return coroutine.create(function()
    while true do
      local ok, v = coroutine.resume(src)
      if not v then return nil end
      coroutine.yield(fn(v))
    end
  end)
end
local function collect(src)
  local out = {}
  while true do local ok, v = coroutine.resume(src) if not v then break end out[#out + 1] = v end
  return out
end
local nums = {} for i = 1, 20 do nums[i] = i end
local result = collect(map(filter(producer(nums), function(x) return x % 3 == 0 end), function(x) return x * x end))
print(table.concat(result, " "))
local sched = {}
local log = {}
local function spawn(name, n) sched[#sched + 1] = coroutine.create(function() for i = 1, n do log[#log + 1] = name .. i; coroutine.yield() end end) end
spawn("A", 3); spawn("B", 1); spawn("C", 2)
while #sched > 0 do
  local task = table.remove(sched, 1)
  coroutine.resume(task)
  if coroutine.status(task) ~= "dead" then sched[#sched + 1] = task end
end
print(table.concat(log, " "))
local acc = coroutine.wrap(function(first)
  local total = first
  while true do local x = coroutine.yield(total) total = total + x end
end)
print(acc(10), acc(5), acc(-3), acc(0.5))
''',
"string_metatable_methods": r'''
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
''',
"misc_semantics": r'''
print(type(print), type(nil), type({}), type("s"), type(2), type(2.0), type(true), type(coroutine.create(print)))
print(tostring(nil), tostring(true), tostring(false), tostring(123), tostring(-1.5))
print(rawequal("a", "a"), rawequal({}, {}), rawequal(1, 1.0), 1 == 1.0, "1" == 1)
local t = {}
t[1.0] = "a"; t[2] = "b"
print(#t, t[1], math.type(next(t)))
local function ret3() return 1, 2, 3 end
local a = {ret3(), ret3(), x = ret3()}
print(#a, a.x)
print((ret3()))
local function noret() end
print(noret(), select("#", noret()), select("#", (noret())))
local f = function(...) return ... end
print(f(1, nil, nil))
print(select("#", f(1, nil, nil)))
print(string.rep("=", 10))
local chained = {} chained.a = {} chained.a.b = function(self, v) return v * 2 end
print(chained.a:b(21), chained.a.b(nil, 4))
local obj = {val = 3}
function obj.get(self) return self.val end
function obj:double() return self.val * 2 end
print(obj:get(), obj.double(obj), obj:double())
print(2^63 == math.maxinteger + 1.0, math.maxinteger // 1 | 0, -0.0 == 0)
''',
"lexer_edge_cases": r'''
-- comment
--[[ long
comment ]] print("after long comment")
--[==[ another
]] still comment ]==] print("after level-2 comment")
print(0x10, 0XfF, 1e2, 1E-2, .5, 5., 3e0, 0x7FFFFFFFFFFFFFFF + 1 == math.mininteger)
print(#[[
x]], [[a
b]], "a\
b" == "a\nb")
print("\a\b\f\v" == string.char(7, 8, 12, 11), "\z
      joined", "\0" == string.char(0), #"\u{7FF}", "\u{10FFFF}" ~= "")
''',
}


def main() -> int:
    lua = sys.argv[1] if len(sys.argv) > 1 else "lua5.4"
    for folder, scripts in ((TASK / "environment" / "examples", EXAMPLES), (HERE / "hidden", HIDDEN)):
        folder.mkdir(parents=True, exist_ok=True)
        for name, src in scripts.items():
            path = folder / f"{name}.lua"
            path.write_text(src.lstrip("\n"))
            proc = subprocess.run([lua, path.name], cwd=folder, capture_output=True, text=True, timeout=30)
            if proc.returncode != 0:
                print(f"ERROR in {path}: {proc.stderr.strip()}")
            path.with_suffix(".out").write_text(proc.stdout)
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
