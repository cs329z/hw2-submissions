long entry(int n) { int[] a=[n]; long s=0; foreach_reverse(i,v;a) { s=cast(long)i*100+v; } return s; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
