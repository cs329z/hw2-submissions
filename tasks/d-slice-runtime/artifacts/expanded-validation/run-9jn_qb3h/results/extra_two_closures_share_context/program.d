int delegate(int) f; int delegate(int) g; void setup(int n) { int x=n; f=delegate(int d) { x+=d; return x; }; g=(int d)=>x+d; } long entry(int n) { setup(n); int a=f(2); return a*100+g(3); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
