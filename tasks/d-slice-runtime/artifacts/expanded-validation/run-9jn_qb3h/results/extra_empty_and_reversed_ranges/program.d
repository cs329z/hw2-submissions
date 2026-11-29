long entry(int n) { long s=0; foreach(i;3..3) { s++; } foreach(i;4..1) { s++; } foreach_reverse(i;4..1) { s++; } return s+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
