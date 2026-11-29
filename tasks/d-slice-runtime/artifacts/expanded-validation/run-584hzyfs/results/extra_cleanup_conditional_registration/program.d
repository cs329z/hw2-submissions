long entry(int n) { long r=0; { scope(exit) r=r*10+1; if(n%2==0) { scope(exit) r=r*10+2; } r=r*10+3; } return r; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
