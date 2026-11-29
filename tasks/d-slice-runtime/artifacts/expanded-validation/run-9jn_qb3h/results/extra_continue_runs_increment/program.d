long entry(int n) { long x=0; for(int i=0;i<5;i++) { if(i%2==0) continue; x+=i; } return x+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
