long entry(int n) { int[] a=[n,2,3,4]; long s=0; foreach_reverse(i,v;a) { s=s*10+cast(long)i+v; } return s; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
