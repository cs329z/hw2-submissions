void f(ref int[] a,int n) { a~=n; } long entry(int n) { int[] a=[1,2]; f(a,n); return a.length*10+a[2]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
