long entry(int n) { string s="ab"; string old=s; s~=s; return cast(int)(old=="ab")*100+cast(int)(s=="abab")*10+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
