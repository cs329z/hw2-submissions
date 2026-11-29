long entry(int n) { long r=0; int i=0; while(i<3) { scope(exit) r=r*10+i; i++; continue; } return r+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
