long entry(int n) { long x=0; for(int i=0;i<3;i++) { for(int j=0;j<4;j++) { x++; if(j==1) break; } x+=10; } return x+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
