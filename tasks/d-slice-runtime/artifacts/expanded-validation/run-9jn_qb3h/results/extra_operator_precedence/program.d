long entry(int n) { return 2+3*4+(20-2)/3+(1<<3)+(17%5)+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
