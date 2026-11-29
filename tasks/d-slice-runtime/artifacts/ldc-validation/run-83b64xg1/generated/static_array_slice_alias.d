long entry(int n) { int[4] a=[n,2,3,4]; int[] b=a[1..$]; b[0]+=n; return a[1]*100+b.length; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
