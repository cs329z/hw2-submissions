long entry(int n) { int[] a=[99,n,2,3,88]; auto b=a[1..4]; long s=0; foreach_reverse(i,v;b) { s=s*10+cast(long)i+v; } return s; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
