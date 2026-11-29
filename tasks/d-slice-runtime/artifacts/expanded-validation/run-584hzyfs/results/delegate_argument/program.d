int twice(int delegate(int) f,int x) { return f(f(x)); }
long entry(int n) { int bias=n+1; return twice((int x) => x+bias,3); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
