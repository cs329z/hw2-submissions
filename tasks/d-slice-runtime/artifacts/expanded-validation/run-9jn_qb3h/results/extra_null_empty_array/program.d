long entry(int n) { int[] a=null; int[] b=[]; return cast(int)(a==b)*100+a.length+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
