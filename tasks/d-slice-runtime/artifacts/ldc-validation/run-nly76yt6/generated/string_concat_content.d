long entry(int n) { string a="ab"; string b=a~"cd"; a~="X"; return (b=="abcd" ? 1000 : 0)+(a=="abX" ? 100 : 0)+(b[1..3]=="bc" ? 10 : 0)+n; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
