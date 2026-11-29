long entry(int n) { string s="cat"; char[] a=s.dup; a[0]='b'; string t=a.idup; a[1]='u'; return (s=="cat" ? 1000 : 0)+(t=="bat" ? 100 : 0)+(a=="but" ? 10 : 0)+n; }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
