int calls; int f(int n) { calls++; return n; } long entry(int n) { int[] a=[1,2,3]; a[]=f(n); return calls*1000+a[0]*100+a[1]*10+a[2]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
