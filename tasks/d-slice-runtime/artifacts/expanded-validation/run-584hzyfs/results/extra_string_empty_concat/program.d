long entry(int n) { string s="ab"; auto a=""~s; auto b=s~""; return cast(int)(a==b)*100+a.length*10+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
