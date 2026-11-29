long entry(int n) { long x=9007199254740993L+n; return x/3; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
