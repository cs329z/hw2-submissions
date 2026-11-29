int calls; int[] make(int n) { calls++; return [n,2,3]; } long entry(int n) { int x=make(n)[$-1]; return calls*100+x; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
