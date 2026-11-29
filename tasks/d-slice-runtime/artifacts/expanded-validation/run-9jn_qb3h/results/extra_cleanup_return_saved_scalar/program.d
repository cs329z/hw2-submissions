int g; int f(int n) { g=n; scope(exit) g=99; return g; } long entry(int n) { int z=f(n); return z*100+g; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
