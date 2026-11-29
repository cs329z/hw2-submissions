long entry(int n) { int[] a=[]; bool x=false && a[0]>0; bool y=true || a[0]>0; return cast(int)x*10+cast(int)y+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
