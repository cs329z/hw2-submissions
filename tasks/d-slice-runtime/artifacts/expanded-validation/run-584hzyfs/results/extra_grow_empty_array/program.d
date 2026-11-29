long entry(int n) { int[] a; a.length=3; return a[0]*100+a[1]*10+a[2]+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
