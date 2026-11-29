long entry(int n) { int[] a=[n,2]; long s=0; foreach(i,ref x;a) { x+=3; s+=a[i]; } return s; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
