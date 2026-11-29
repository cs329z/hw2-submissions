long entry(int n) { long r=0; for(int i=0;i<3;i++) { scope(exit) r=r*10+1; { scope(exit) r=r*10+2; break; } } return r+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
