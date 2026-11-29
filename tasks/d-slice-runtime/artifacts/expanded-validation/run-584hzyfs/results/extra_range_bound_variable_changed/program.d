long entry(int n) { int hi=3; long s=0; foreach(i;0..hi) { hi=0; s+=i; } return s+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
