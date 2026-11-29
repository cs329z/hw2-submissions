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
