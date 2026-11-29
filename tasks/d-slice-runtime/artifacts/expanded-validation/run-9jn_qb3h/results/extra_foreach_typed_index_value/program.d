long entry(int n) { int[] a=[n,2,3]; long s=0; foreach(size_t i,int v;a) { s+=cast(long)i*10+v; } return s; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
