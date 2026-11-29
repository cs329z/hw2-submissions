int[] f(int[] a) { scope(exit) a.length=1; return a; } long entry(int n) { int[] a=[n,2,3]; auto b=f(a); return a.length*10+b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
