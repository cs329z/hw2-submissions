void trim(ref int[] a) { a=a[1..$-1]; }
long entry(int n) { int[] a=[n,2,3,4]; trim(a); a[0]+=n; return a.length*100+a[0]*10+a[1]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
