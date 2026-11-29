long entry(int n) { return cast(int)(n&&7)*100+cast(int)(n||9)*10+cast(int)!n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
