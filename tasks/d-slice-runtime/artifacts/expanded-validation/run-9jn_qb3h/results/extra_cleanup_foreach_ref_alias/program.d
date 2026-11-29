long entry(int n) { int[] a=[n,2]; long r=0; foreach(i,ref x;a) { scope(exit) r+=a[i]; x+=3; } return r; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
