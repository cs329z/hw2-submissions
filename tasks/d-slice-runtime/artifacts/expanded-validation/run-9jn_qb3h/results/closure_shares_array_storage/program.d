int delegate(int) maker(int[] a) { return delegate(int x) { a[0]+=x; return a[0]; }; }
long entry(int n) { int[] a=[n,2]; auto f=maker(a[0..1]); int x=f(4); return x*100+a[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
