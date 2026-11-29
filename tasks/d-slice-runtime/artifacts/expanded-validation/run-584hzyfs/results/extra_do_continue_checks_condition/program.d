long entry(int n) { int x=0; do { x++; continue; } while(x<3); return x+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
