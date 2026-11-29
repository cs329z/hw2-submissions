long entry(int n) { int x=n; int a=++x; int b=x--; int c=--x; int d=x++; return a*1000+b*100+c*10+d; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
