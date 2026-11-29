int[] a; int f() { foreach(ref x;a) { x=8; return x; } return 0; } long entry(int n) { a=[n]; int z=f(); return a[0]*10+z; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
