long entry(int n) { long x=0x100000000L; long y=4000000000L; return x-y+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
