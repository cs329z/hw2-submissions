long trace;
void hit(int n) { trace=trace*10+n; }
long entry(int n) { { scope(exit) hit(1); scope(exit) hit(2); hit(3); } return trace+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
