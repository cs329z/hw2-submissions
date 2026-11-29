long entry(int n) { long r=0; do { scope(exit) r+=7; break; } while(true); return r+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
