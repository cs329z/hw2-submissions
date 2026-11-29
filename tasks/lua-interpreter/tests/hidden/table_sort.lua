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
