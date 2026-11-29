long entry(int n) { return n<0 ? 11 : n==0 ? 22 : 33; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
