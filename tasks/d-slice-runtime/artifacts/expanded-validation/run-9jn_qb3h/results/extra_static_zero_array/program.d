long entry(int n) { int[0] a; int[] b=a[]; return a.length*100+b.length+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
