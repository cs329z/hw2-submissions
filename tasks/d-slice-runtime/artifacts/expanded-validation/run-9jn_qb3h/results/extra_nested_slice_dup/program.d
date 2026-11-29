long entry(int n) { int[] a=[n,2,3,4,5]; auto b=a[1..$][1..3].dup; b[0]=9; return a[2]*100+b[0]*10+b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
