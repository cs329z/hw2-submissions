int calls; int f() { calls++; return 1; } long entry(int n) { int[] a=[n,2,3]; a[f()]+=5; return calls*100+a[1]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
