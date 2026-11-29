long entry(int n) { string a="A\0BC"; auto b=a[1..$-1]; return a.length*10000+b.length*1000+cast(int)b[0]*100+cast(int)b[1]+n; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
