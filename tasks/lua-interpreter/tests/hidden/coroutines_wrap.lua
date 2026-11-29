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
