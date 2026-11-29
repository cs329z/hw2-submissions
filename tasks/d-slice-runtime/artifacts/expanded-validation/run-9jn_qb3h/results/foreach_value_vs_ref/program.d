long entry(int n) { int[] a=[n,2,3]; foreach(v;a) { v+=10; } foreach(ref v;a) { v+=2; } return a[0]*100+a[1]*10+a[2]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
