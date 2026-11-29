int[] make(int n) { int[] a=[n,n+1,n+2]; return a[1..$]; }
long entry(int n) { auto a=make(n); auto b=make(n+10); a[0]+=2; return a[0]*100+b[0]; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
