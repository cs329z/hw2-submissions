void f(ref int[] a) { a.length=1; } long entry(int n) { int[] a=[n,2,3]; f(a); return a.length*10+a[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
