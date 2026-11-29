long entry(int n) { int[] a=[n,2]; a~=a; return a.length*1000+a[0]*100+a[2]*10+a[3]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
