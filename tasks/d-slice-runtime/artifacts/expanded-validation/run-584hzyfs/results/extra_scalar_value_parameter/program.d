int f(int x) { x+=10; return x; } long entry(int n) { int x=n; int y=f(x); return x*100+y; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
