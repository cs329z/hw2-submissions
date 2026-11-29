string part(string s,int n) { return s[n%3..$]; }
long entry(int n) { auto a=part("abcdef",n); return a.length*100+cast(int)a[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
