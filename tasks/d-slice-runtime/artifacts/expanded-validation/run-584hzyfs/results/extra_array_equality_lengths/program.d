long entry(int n) { int[] a=[n,2]; int[] b=[n]; return cast(int)(a==b)*100+cast(int)(a!=b)*10+cast(int)(a==a.dup); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
