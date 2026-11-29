long entry(int n) { int x=n; void f(int d) { x+=d; } f(2); f(3); return x; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
