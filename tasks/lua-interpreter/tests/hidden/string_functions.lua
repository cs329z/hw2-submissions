local s = "Hello, World"
print(#s, s:len(), s:sub(1, 5), s:sub(-5), s:sub(-5, -2), s:sub(8), s:sub(0), s:sub(5, 2) == "", s:sub(-100, 3))
print(s:upper(), s:lower(), s:reverse(), ("ab"):rep(3), ("ab"):rep(3, ","), ("x"):rep(0), ("x"):rep(-1) == "")
print(s:byte(), s:byte(1, 3), s:byte(-1), string.char(72, 105, 33), string.char())
print(("abc"):byte(10), select("#", ("abc"):byte(10)), ("\65\066\x43\u{44}"):byte(1, -1))
print(("%d items"):format(3), #"\n\t\\", ("a\0b"):len(), "tab:\t|")
print(string.len(""), ("x"):sub(2), string.upper("mIxEd 123"), string.rep("ab", 2, ""))
local long = [[
first line
second "line"]]
print(long, #long)
print([==[with ]] inside]==], "esc\"aped\'", 'single "q"', "a\z
       b", "line\
break")
print("\x41\x42", "\u{48}\u{49}", "\49\50\51", "\104\105")
