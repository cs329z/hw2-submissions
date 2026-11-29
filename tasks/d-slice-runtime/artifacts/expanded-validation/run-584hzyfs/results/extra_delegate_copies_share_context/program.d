int delegate(int) make(int x) { return delegate(int d) { x+=d; return x; }; } long entry(int n) { auto f=make(n); auto g=f; int a=f(2); int b=g(3); return a*100+b; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
