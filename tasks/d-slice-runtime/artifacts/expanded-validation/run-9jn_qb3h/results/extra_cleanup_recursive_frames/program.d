long r; int f(int x) { scope(exit) r+=x; if(x==0) return 0; return f(x-1)+1; } long entry(int n) { int z=f(n); return r*100+z; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
