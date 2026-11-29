long entry(int n) { return cast(int)(n<0)+cast(int)(n<=0)*2+cast(int)(n>0)*4+cast(int)(n>=0)*8+cast(int)(n==0)*16+cast(int)(n!=0)*32; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
