long entry(int n) { string a="abc"; auto b=a[0..n+4]; return b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
