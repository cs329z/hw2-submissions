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
