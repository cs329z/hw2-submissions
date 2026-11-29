long entry(int n) { long x=0; do { x++; } while(false); return x+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
