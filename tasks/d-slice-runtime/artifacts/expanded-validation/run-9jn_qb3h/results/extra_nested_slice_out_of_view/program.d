long entry(int n) { int[] a=[1,2,3,4,5]; auto b=a[1..3]; return b[n+2]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
