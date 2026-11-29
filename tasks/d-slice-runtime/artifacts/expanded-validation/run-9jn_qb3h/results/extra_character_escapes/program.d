long entry(int n) { return cast(int)'\n'*10000+cast(int)'\t'*100+cast(int)'\\'+cast(int)'\''+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
