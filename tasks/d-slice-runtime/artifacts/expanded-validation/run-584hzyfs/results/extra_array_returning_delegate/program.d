int[] delegate(int) make(int[] a) { return (int x)=>a[x..$]; } long entry(int n) { int[] a=[n,2,3]; auto f=make(a); auto b=f(1); b[0]=9; return a[1]*100+b.length; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
