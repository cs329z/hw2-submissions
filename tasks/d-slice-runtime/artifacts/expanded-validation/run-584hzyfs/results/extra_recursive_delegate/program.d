long entry(int n) { int delegate(int) f; f=(int x)=>x<=0 ? 0 : x+f(x-1); return f(n); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
