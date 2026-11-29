int f(int[2] a) { a[0]=9; return a[0]; } long entry(int n) { int[2] a=[n,2]; int x=f(a); return a[0]*100+x; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
