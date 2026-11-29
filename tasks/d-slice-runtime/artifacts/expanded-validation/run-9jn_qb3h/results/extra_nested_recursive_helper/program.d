long entry(int n) { int sum(int x) { return x==0 ? 0 : x+sum(x-1); } return sum(n); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
