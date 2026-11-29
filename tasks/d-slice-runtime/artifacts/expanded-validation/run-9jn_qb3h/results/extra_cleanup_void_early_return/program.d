long r; void f(int n) { scope(exit) r+=7; if(n%2==0) return; r+=3; } long entry(int n) { f(n); return r; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
