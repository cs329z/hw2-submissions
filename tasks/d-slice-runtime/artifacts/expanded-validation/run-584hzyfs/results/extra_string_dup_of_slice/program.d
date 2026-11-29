long entry(int n) { string s="abcd"; char[] b=s[1..3].dup; b[0]='X'; return cast(int)(s=="abcd")*100+cast(int)(b=="Xc")*10+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
