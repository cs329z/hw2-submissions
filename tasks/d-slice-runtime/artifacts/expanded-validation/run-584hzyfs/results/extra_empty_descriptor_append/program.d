long entry(int n) { int[] a=[]; auto b=a; b~=n; return a.length*10+b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
