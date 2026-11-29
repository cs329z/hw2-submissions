long entry(int n) { string s="\0A\0"; return s.length*1000+cast(int)s[0]*100+cast(int)s[1]+cast(int)s[2]+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
