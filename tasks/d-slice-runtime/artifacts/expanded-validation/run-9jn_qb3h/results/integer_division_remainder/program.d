long entry(int n) { int a = -n - 17; return (a / 5) * 100 + a % 5; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
