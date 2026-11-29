long entry(int n) { long r=0; for(int i=0;i<0;i++) { scope(exit) r+=100; } foreach(v;0..0) { scope(exit) r+=10; } return r+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
