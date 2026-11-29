long entry(int n) { int[] a=[n,2]; auto b=a.dup; bool same=a==b; b[0]++; return (same ? 100 : 0)+(a!=b ? 10 : 0)+(a[1..$]==[2] ? 1 : 0); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
