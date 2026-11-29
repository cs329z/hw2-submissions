long entry(int n) { int[] a=[]; return n>=0 ? n+7 : a[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
