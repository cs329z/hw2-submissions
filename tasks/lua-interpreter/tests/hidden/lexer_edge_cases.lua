-- comment
--[[ long
comment ]] print("after long comment")
--[==[ another
]] still comment ]==] print("after level-2 comment")
print(0x10, 0XfF, 1e2, 1E-2, .5, 5., 3e0, 0x7FFFFFFFFFFFFFFF + 1 == math.mininteger)
print(#[[
x]], [[a
b]], "a\
b" == "a\nb")
print("\a\b\f\v" == string.char(7, 8, 12, 11), "\z
      joined", "\0" == string.char(0), #"\u{7FF}", "\u{10FFFF}" ~= "")
