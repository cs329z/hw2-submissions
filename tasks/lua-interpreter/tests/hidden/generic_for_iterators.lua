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
