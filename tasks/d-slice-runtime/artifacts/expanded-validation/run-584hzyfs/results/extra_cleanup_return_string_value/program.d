string f() { string x="abc"; scope(exit) x="Z"; return x; } long entry(int n) { return cast(int)(f()=="abc")*100+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
