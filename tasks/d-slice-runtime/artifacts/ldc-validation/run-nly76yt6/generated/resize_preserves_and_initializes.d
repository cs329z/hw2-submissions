long entry(int n) { int[] a=[n,2]; a.length=5; int z=a[4]; a[3]=7; a.length=4; return a.length*1000+a[0]*100+a[3]*10+z; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
