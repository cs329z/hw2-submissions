long entry(int n) { int[2] a=[n,2]; auto b=a.dup; b[0]=9; return a[0]*100+b[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
