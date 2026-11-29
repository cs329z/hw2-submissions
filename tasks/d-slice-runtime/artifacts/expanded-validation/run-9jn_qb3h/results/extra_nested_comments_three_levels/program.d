/+ a /+ b /+ c +/ d +/ e +/ long entry(int n) { return n/+ x +/+2; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
