long trace;
long entry(int n) { for(int i=0;i<4;i++) { scope(exit) trace=trace*10+i+1; if(i==0) continue; if(i==2) break; } return trace+n; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
