int delegate(int) make(int x) { scope(exit) x+=7; return (int y)=>x+y; } long entry(int n) { auto f=make(n); return f(2); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
