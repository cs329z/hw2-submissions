long entry(int n) { int[] a; auto b=a[0..0]; auto c=b[]; return c.length+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
