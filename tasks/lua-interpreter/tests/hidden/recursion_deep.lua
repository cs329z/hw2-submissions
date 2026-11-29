local function depth(n) if n == 0 then return 0 end return 1 + depth(n - 1) end
print(depth(180))
local function ack(m, n)
  if m == 0 then return n + 1 elseif n == 0 then return ack(m - 1, 1) else return ack(m - 1, ack(m, n - 1)) end
end
print(ack(2, 3))
local is_even, is_odd
function is_even(n) if n == 0 then return true end return is_odd(n - 1) end
function is_odd(n) if n == 0 then return false end return is_even(n - 1) end
print(is_even(100), is_odd(77))
local function hanoi(n, a, b, c, moves) if n == 0 then return moves end
  moves = hanoi(n - 1, a, c, b, moves); moves = moves + 1; return hanoi(n - 1, c, b, a, moves) end
print(hanoi(10, "A", "B", "C", 0))
local memo = {}
local function f(n) if n <= 2 then return 1 end if memo[n] then return memo[n] end local v = f(n - 1) + f(n - 2) memo[n] = v return v end
print(f(90))
local function sum_list(t, i) i = i or 1 if i > #t then return 0 end return t[i] + sum_list(t, i + 1) end
local big = {} for i = 1, 150 do big[i] = i end
print(sum_list(big))
