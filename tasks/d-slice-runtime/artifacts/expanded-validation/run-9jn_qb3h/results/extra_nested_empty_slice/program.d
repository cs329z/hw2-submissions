long entry(int n) { int[] a=[n,2,3,4]; auto b=a[1..3]; auto c=b[1..1]; return c.length*100+b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
