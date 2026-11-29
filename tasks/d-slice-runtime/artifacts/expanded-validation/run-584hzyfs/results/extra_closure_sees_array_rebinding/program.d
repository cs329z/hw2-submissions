long entry(int n) { int[] a=[n,2]; auto f=(int i)=>a[i]; a=[7,8]; return f(0)*100+f(1); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
