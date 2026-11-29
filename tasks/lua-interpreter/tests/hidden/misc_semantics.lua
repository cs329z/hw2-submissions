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
