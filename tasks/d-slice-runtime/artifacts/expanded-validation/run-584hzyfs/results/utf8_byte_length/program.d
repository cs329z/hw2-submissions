long entry(int n) { string a="é猫"; return a.length*10000+cast(int)a[0]*100+cast(int)a[1]+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
