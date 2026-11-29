local t = {10, 20, 30, x = "a", ["y z"] = "b"}
t[#t + 1] = 40
print(#t, t[1], t[4], t.x, t["y z"])
table.insert(t, 1, 5)
print(table.concat(t, ","))
print(table.remove(t), table.concat(t, ","))
