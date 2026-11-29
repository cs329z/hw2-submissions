void inc(ref int x,int by) { x+=by; }
long entry(int n) { int x=n; inc(x,3); int[] a=[1,2]; inc(a[1],x); return x*100+a[1]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
