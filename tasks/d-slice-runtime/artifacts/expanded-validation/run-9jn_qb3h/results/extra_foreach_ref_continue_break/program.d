long entry(int n) { int[] a=[n,2,3]; foreach(i,ref x;a) { x+=4; if(i==0) continue; break; } return a[0]*100+a[1]*10+a[2]; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
