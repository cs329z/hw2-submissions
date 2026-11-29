long entry(int n) { long r=0; for(int i=0;i<5;i++) { scope(exit) r=r*10+i+1; if(i==4) continue; if(i==0) break; } return r+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
