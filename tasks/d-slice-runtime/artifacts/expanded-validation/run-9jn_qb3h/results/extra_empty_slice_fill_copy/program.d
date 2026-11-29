long entry(int n) { int[] a=[n,2]; int[] b=[]; a[1..1]=9; a[0..0]=b[]; return a[0]*10+a[1]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
