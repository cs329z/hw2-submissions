int calls; int idx() { calls++; return 1; } void f(ref int x) { x+=3; x+=4; } long entry(int n) { int[] a=[n,2]; f(a[idx()]); return calls*100+a[1]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
