long entry(int n) { int x=n; auto f=(int v) => x+v; x+=10; return f(2); }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
