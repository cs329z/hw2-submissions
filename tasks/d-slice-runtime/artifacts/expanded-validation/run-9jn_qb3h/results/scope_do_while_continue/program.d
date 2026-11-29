long entry(int n) { int i=0; long s=0; do { scope(exit) s=s*10+i; ++i; if(i==1) continue; } while(i<3); return s+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
