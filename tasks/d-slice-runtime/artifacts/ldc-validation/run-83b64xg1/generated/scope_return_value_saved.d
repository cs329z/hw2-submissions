int trace;
int work(int n) { int x=n+3; scope(exit) { trace=x; x=99; } return x; }
long entry(int n) { int r=work(n); return r*100+trace; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
