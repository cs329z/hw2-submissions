long entry(int n) { int[] a=[1,2,3]; return a[a.length+n]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
