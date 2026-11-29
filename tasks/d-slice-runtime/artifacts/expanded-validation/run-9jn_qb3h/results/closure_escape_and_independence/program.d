int delegate(int) make(int bias) { return (int x) => x+bias; }
long entry(int n) { auto a=make(n); auto b=make(n+10); return a(3)*100+b(3); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
