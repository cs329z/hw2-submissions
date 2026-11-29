long entry(int n) { return (n/-5)*100+n%-5; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
