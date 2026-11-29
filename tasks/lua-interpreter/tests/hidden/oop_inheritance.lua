local Animal = {}
Animal.__index = Animal
function Animal.new(name, sound)
  local self = setmetatable({}, Animal)
  self.name, self.sound = name, sound
  return self
end
function Animal:speak() return self.name .. " says " .. self.sound end
function Animal:kind() return "animal" end
local Dog = setmetatable({}, {__index = Animal})
Dog.__index = Dog
function Dog.new(name)
  local self = Animal.new(name, "woof")
  return setmetatable(self, Dog)
end
function Dog:kind() return "dog (" .. Animal.kind(self) .. ")" end
function Dog:fetch(n) n = n or 1 return string.rep("ball ", n) end
local a, d = Animal.new("cat", "meow"), Dog.new("rex")
print(a:speak(), a:kind())
print(d:speak(), d:kind(), d:fetch(2))
print(getmetatable(d) == Dog, getmetatable(Dog).__index == Animal, d.fetch ~= nil, a.fetch)
local Stack = {}
Stack.__index = Stack
Stack.__len = function(s) return #s.items end
function Stack.new() return setmetatable({items = {}}, Stack) end
function Stack:push(...) for _, v in ipairs({...}) do self.items[#self.items + 1] = v end return self end
function Stack:pop() return table.remove(self.items) end
local s = Stack.new():push(1, 2, 3):push(4)
print(#s, s:pop(), s:pop(), #s)
local Account = {balance = 0}
Account.__index = Account
function Account:deposit(v) self.balance = self.balance + v end
local acc = setmetatable({}, Account)
acc:deposit(100); acc:deposit(50.5)
print(acc.balance, Account.balance, rawget(acc, "balance"))
