long entry(int n) { string s="abcdef"; auto t=s[1..$-1][1..3]; return cast(int)t[0]*100+cast(int)t[1]+t[$..$].length+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
