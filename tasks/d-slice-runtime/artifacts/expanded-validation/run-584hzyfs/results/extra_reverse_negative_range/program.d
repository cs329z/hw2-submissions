long entry(int n) { long s=0; foreach_reverse(int i;-3..2) { s=s*10+i; } return s+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
