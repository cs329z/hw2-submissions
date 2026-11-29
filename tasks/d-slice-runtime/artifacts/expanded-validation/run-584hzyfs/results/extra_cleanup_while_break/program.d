long entry(int n) { long r=0; while(true) { scope(exit) r+=7; break; } return r+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
