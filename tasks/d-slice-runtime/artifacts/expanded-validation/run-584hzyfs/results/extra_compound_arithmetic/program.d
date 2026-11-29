long entry(int n) { int x=n+20; x+=3; x-=1; x*=3; x/=2; x%=17; return x; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
