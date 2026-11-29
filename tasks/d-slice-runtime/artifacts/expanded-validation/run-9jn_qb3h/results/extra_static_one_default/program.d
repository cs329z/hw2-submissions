long entry(int n) { int[1] a; return a[0]*100+a.length+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
