long entry(int n) { int[3] a=[n,2,3]; int[3] b=a; b[0]+=20; return a[0]*100+b[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
