long f(ref int x,ref int y) { x=9; return y; } long entry(int n) { int[] a=[n]; return f(a[0],a[0]); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
