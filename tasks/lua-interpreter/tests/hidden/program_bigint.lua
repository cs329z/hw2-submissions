local BASE, WIDTH = 10000000, 7
local Big = {}
Big.__index = Big
local function norm(d) while #d > 1 and d[#d] == 0 do d[#d] = nil end return d end
function Big.from(n) local d = {} if n == 0 then d[1] = 0 end while n > 0 do d[#d + 1] = n % BASE; n = n // BASE end return setmetatable(d, Big) end
function Big.__add(a, b)
  local r, carry = {}, 0
  for i = 1, math.max(#a, #b) do
    local s = (a[i] or 0) + (b[i] or 0) + carry
    r[i] = s % BASE; carry = s // BASE
  end
  if carry > 0 then r[#r + 1] = carry end
  return setmetatable(r, Big)
end
function Big.__mul(a, b)
  local r = {}
  for i = 1, #a + #b do r[i] = 0 end
  for i = 1, #a do
    local carry = 0
    for j = 1, #b do
      local cur = r[i + j - 1] + a[i] * b[j] + carry
      r[i + j - 1] = cur % BASE; carry = cur // BASE
    end
    local k = i + #b
    while carry > 0 do local cur = r[k] + carry; r[k] = cur % BASE; carry = cur // BASE; k = k + 1 end
  end
  return setmetatable(norm(r), Big)
end
function Big.__tostring(a)
  local parts = {tostring(a[#a])}
  for i = #a - 1, 1, -1 do parts[#parts + 1] = string.format("%0" .. WIDTH .. "d", a[i]) end
  return table.concat(parts)
end
function Big.__eq(a, b) return tostring(a) == tostring(b) end
local f = Big.from(1)
for i = 2, 60 do f = f * Big.from(i) end
print(tostring(f))
local a, b = Big.from(0), Big.from(1)
for i = 1, 200 do a, b = b, a + b end
print(tostring(a), #tostring(a))
print(Big.from(12345678901) * Big.from(98765432109) == Big.from(1219326311248285321112635269), tostring(Big.from(0) * Big.from(5)))
local p = Big.from(2) local r = Big.from(1)
for i = 1, 128 do r = r * p end
print(tostring(r))
