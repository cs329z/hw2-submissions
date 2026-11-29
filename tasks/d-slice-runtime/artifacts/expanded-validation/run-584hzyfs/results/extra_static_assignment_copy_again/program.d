long entry(int n) { int[2] a=[n+1,2]; int[2] b=[3,4]; b=a; b[0]=9; return a[0]*10+b[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
