long entry(int n) { long x=0; while(false) { x+=100; } for(int i=2;i<2;i++) { x+=10; } return x+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
