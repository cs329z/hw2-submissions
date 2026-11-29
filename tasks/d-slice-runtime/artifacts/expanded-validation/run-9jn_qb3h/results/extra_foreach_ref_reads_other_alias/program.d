long entry(int n) { int[] a=[n]; foreach(ref x;a) { a[0]=7; return x; } return 0; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
