long entry(int n) { int[] a=[]; long s=0; foreach(v;a) { s+=100; } foreach_reverse(v;a) { s+=10; } return s+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
