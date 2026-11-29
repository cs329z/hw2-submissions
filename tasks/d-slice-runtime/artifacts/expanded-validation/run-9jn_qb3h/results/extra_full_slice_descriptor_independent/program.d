long entry(int n) { int[] a=[n,2,3]; auto b=a[]; b.length=1; b[0]+=2; return a.length*100+a[0]*10+b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
