long entry(int n) { int a(int x) { return x==0 ? 1 : b(x-1); } int b(int x) { return x==0 ? 0 : a(x-1); } return a(n); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
