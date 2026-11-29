long entry(int n) { int[] a=[n,2]; foreach(int x;a) { x=99; } return a[0]*100+a[1]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
