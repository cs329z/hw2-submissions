int f(ref int x) { scope(exit) x+=10; return x; } long entry(int n) { int[] a=[n]; int z=f(a[0]); return z*100+a[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
