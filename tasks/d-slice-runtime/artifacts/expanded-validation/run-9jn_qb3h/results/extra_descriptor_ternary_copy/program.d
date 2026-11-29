long entry(int n) { int[] a=[n,2,3]; int[] b=[4,5]; auto c=n%2==0 ? a : b; c.length=0; return a.length*10+b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
