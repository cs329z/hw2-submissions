long entry(int n) { int[] a; int before=cast(int)a.length; a~=n; return before*100+a.length*10+a[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
