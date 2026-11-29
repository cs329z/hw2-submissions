long entry(int n) { int[] a=[1,2,3]; int i=-1-n; auto b=a[i..2]; return b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
