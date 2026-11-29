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
