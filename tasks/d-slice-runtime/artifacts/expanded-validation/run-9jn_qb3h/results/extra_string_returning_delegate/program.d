string delegate(int) make(string s) { return (int x)=>s[x..$]; } long entry(int n) { auto f=make("abcd"); string t=f(n%4); return t.length*100+cast(int)t[0]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
