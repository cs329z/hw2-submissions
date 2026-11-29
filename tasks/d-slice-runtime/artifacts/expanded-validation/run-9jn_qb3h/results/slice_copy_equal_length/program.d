long entry(int n) { int[] a=[1,2,3,4]; int[] b=[n,n+1]; a[1..3]=b[]; b[0]=99; return a[0]+a[1]*10+a[2]*100+a[3]*1000; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
