local ok, err = pcall(function() error({code = 42}) end)
print(ok, type(err), err.code)
print(pcall(error, "plain", 0))
print(select("#", pcall(function() return 1, 2, 3 end)))
