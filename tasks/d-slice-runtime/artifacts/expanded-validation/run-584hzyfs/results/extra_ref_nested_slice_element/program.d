void f(ref int x) { x+=7; } long entry(int n) { int[] a=[1,n,3]; f(a[1..$][0]); return a[1]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
