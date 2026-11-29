long entry(int n) { auto f=delegate(ref int x) { x+=3; }; int[] a=[n]; f(a[0]); return a[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
