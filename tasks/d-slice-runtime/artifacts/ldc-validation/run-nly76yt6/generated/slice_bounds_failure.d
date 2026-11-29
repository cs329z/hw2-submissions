long entry(int n) { int[] a=[1,2,3]; auto b=a[1..a.length+1+n]; return b.length; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
