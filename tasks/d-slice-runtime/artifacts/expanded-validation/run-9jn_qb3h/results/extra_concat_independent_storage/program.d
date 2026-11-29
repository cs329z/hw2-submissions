long entry(int n) { int[] a=[n,2]; int[] b=[3,4]; auto c=a~b; c[0]=9; c[2]=8; return a[0]*100+b[0]*10+c.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
