int delegate(int) make(int[] a) { return delegate(int x) { a.length=1; return a[0]+x; }; } long entry(int n) { int[] a=[n,2,3]; auto f=make(a); int x=f(2); return a.length*100+x; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
