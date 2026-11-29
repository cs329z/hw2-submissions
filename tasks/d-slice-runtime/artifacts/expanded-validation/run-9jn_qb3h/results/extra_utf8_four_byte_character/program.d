long entry(int n) { string s="🙂x"; return s.length*1000+cast(int)s[0]*10+cast(int)s[$-1]+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
