long trace;
int f(int n) { if(n%2==0) return 1; scope(exit) trace+=10; return 2; }
long entry(int n) { int r=f(n); return trace+r; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
