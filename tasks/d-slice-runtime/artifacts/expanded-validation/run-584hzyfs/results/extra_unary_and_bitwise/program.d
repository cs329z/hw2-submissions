long entry(int n) { int x=n; return (+x)*100+(-x)*10+(~x & 15)+(x^3)+(x|4); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
