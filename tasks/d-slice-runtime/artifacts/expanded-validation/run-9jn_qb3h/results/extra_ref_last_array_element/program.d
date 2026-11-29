void f(ref int x) { x+=9; } long entry(int n) { int[] a=[1,n]; f(a[$-1]); return a[1]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
