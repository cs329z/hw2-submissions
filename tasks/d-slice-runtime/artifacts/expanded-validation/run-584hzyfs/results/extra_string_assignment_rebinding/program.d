long entry(int n) { string a="abc"; string b=a; b=b[1..$]~"x"; return cast(int)(a=="abc")*100+cast(int)(b=="bcx")*10+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
