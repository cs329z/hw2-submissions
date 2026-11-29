void f(ref int x,ref int y) { x=7; y+=x; } long entry(int n) { int x=n; f(x,x); return x; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
