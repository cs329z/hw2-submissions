long entry(int n) { return cast(int)cast(char)(256+n); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
