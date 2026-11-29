void f(int[] a) { a.length=1; } long entry(int n) { int[] a=[n,2,3]; f(a); return a.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
