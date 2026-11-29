void f(string s) { s=s[1..$]~"Z"; } long entry(int n) { string s="abc"; f(s); return cast(int)(s=="abc")*100+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
