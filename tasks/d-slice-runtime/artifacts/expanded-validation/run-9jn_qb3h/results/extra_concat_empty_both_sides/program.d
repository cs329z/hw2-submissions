long entry(int n) { int[] e=[]; int[] a=[n]; auto b=e~a; auto c=a~e; return b.length*100+c.length*10+b[0]+c[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
