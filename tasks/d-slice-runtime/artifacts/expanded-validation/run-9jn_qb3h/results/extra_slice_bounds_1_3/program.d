long entry(int n) { int[] a=[n,2,3]; auto b=a[1..3]; long s=0; foreach(v;b) { s=s*10+v; } return b.length*1000+s; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
