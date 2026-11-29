long entry(int n) { int delegate(int) f; { int x=n+5; f=(int y)=>x+y; } return f(2); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
