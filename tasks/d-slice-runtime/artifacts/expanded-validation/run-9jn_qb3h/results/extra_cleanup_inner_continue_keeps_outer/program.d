long entry(int n) { long r=0; for(int i=0;i<2;i++) { scope(exit) r=r*10+9; for(int j=0;j<2;j++) { scope(exit) r=r*10+j+1; continue; } } return r+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
