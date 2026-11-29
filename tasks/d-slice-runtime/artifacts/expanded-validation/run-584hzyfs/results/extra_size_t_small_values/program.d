long entry(int n) { size_t x=cast(size_t)(n+20); return cast(long)x+3; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
