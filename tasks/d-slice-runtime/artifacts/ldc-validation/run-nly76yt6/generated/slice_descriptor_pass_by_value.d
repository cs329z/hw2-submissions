void alter(int[] a) { a[0]+=10; a=a[1..$]; a[0]+=20; }
long entry(int n) { int[] a=[n,2,3]; alter(a); return a.length*1000+a[0]*10+a[1]; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
