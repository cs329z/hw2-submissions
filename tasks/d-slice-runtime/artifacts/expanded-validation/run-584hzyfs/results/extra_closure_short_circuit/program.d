long entry(int n) { int x=n; auto f=delegate(int d) { x+=d; return x; }; bool b=false && f(9)>0; return x+cast(int)b; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
