int[] f(int[] a) { return a; } long entry(int n) { int[] a=[n,2,3]; auto b=f(a); b.length=1; return a.length*10+b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
