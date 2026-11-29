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
