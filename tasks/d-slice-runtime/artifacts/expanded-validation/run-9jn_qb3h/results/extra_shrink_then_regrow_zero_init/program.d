long entry(int n) { int[] a=[n,22,33]; a.length=1; a.length=3; return a[0]*100+a[1]*10+a[2]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
