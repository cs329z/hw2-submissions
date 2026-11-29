long entry(int n) { int[] a=[1,2,3]; a.length=0; a~=n; return a.length*100+a[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
