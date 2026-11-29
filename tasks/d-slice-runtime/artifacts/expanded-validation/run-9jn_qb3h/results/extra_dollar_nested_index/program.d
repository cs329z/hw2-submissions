long entry(int n) { int[] a=[n,11,22,33]; int[] b=[0,2]; return a[b[$-1]]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
