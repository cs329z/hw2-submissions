long entry(int n) { int helper(int x) { return later(x); } return helper(n); } int later(int x) { return x+7; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
