long entry(int n) { int[3] a=[1,2,3]; int[] v=a[]; a=[n,5,6]; return v[0]*100+v[1]*10+a[2]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
