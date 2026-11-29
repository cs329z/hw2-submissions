string f(string s) { string t=s[1..$]~"Q"; return t; } long entry(int n) { string x=f("abc"); return cast(int)(x=="bcQ")*100+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
