long entry(int n) { string a; string b=""; return cast(int)(a==b)*100+a[0..0].length+b[].length+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
