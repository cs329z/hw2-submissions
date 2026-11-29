long entry(int n) { int[] a=[1,2,3]; int i=n+4; auto b=a[i..i]; return b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
