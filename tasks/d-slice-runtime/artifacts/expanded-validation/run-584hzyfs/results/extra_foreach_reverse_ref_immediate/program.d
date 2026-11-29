long entry(int n) { int[] a=[1,n]; long r=0; foreach_reverse(ref x;a) { x=9; r=a[1]; break; } return r; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
