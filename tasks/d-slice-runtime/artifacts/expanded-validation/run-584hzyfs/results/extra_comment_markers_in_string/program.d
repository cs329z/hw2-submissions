long entry(int n) { string s="/*x*/ // /+z+/"; return s.length*100+cast(int)s[0]+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
