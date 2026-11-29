long entry(int n) { string a="X"; return a.length*1000+cast(int)a[0]*10+a[$..$].length+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
