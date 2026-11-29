long entry(int n) { string s="a\"\\\n\t\0z"; return s.length*10000+cast(int)s[1]*100+cast(int)s[2]+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
