int[] f(int[] a,int n) { scope(exit) a[1]=n+20; return a[1..$]; }
long entry(int n) { int[] a=[1,2,3]; auto b=f(a,n); return b[0]*100+a[1]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
