long entry(int n) { int[] a; a~=n; a~=[2,3]; auto b=a~[4,5]; b[0]+=10; return a[0]*10000+a.length*1000+b.length*100+b[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
