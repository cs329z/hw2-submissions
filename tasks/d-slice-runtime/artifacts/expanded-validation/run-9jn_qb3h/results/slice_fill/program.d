long entry(int n) { int[] a=[1,2,3,4,5]; a[1..4]=n; return a[0]+a[1]*10+a[2]*100+a[3]*1000+a[4]*10000; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
