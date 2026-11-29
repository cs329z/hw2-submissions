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
