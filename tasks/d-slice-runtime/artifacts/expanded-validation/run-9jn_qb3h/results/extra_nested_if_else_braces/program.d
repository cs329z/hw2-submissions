long entry(int n) { int x=0; if(n>=0) { if(n==0) x=1; else x=2; } return x; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
