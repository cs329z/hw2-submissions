long entry(int n) { int x=0; for(;;) { x++; if(x==3) break; } return x+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
