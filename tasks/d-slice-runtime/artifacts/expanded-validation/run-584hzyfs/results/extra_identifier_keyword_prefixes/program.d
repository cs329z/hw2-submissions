long entry(int n) { int returned=n; int integer=2; int foreachValue=3; return returned+integer+foreachValue; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
