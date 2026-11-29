long entry(int n) { int[2] a=[1,2]; int i=n+2; return a[i]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
