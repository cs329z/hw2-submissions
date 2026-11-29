long entry(int n) { string s="é猫"; auto t=s[1..3]; return t.length*10000+cast(int)t[0]*100+cast(int)t[1]+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
