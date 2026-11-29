long entry(int n) { int[] a=[n,2,3,4]; a[0..2]=a[2..4]; return a[0]*1000+a[1]*100+a[2]*10+a[3]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
