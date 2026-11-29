int calls; int lo() { calls++; return 0; } int hi() { calls++; return 3; } long entry(int n) { long s=0; foreach(i;lo()..hi()) { s+=i; } return calls*100+s+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
