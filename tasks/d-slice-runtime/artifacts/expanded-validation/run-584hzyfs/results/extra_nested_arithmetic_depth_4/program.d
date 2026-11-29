long entry(int n) { return ((((((((n) * 2 - 1)) * 3 - 2)) * 4 - 3)) * 5 - 4); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
