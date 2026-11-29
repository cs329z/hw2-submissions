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
