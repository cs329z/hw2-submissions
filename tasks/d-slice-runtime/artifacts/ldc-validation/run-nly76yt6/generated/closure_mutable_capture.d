int delegate(int) counter(int x) { return delegate(int delta) { x+=delta; return x; }; }
long entry(int n) { auto a=counter(n); int x=a(2); int y=a(3); return x*100+y; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
