print(string.match("key = value", "(%w+)%s*=%s*(%w+)"))
print(string.gsub("hello world", "o", "0"))
for w in string.gmatch("one two three", "%a+") do io.write("[", w, "]") end
print()
