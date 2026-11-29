long entry(int n) { int[] a=[n]; long r=0; foreach(ref x;a) { x=9; r=a[0]; } return r; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
