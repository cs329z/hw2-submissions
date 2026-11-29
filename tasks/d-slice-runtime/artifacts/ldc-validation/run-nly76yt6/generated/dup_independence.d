long entry(int n) { int[] a=[n,2,3]; auto b=a.dup; b[0]+=5; a[1]+=7; return a[0]*1000+b[0]*100+b[1]*10+a[1]; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
