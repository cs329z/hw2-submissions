int[] g; long entry(int n) { g~=n; return g.length*100+g[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
