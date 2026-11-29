long entry(int n) { long s=0; foreach(i;1..n+2) { s+=i; } foreach_reverse(i;0..4) { s=s*10+i; } return s; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
