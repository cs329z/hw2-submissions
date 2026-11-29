long entry(int n) { long r=0; { int x=n; scope(exit) r=x; x+=7; } return r; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
