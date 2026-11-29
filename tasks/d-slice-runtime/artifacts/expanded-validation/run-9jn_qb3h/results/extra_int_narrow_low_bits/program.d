long entry(int n) { long x=4294967296L+n; return cast(int)x; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
