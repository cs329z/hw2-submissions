long trace;
int f(int n) { scope(exit) trace=trace*10+1; { scope(exit) trace=trace*10+2; if(n%2==0) return n; } return n+1; }
long entry(int n) { int r=f(n); return trace*100+r; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
