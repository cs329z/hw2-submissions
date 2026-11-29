long entry(int n) { int x=n; long r=0; { scope(exit) r=x; scope(exit) x+=3; } return r; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
