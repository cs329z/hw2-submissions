long entry(int n) { int[] a=[1,2,3,4,5,6]; auto b=a[1..2]; auto c=b[]; c[0]=n+9; long s=0; foreach(v;a) { s=s*10+v; } return s; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
