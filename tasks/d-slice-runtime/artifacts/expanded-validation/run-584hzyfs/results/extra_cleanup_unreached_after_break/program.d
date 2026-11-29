long entry(int n) { long r=0; while(true) { break; scope(exit) r+=100; } return r+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
