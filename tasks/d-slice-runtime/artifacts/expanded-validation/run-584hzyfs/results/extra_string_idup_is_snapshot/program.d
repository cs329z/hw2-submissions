long entry(int n) { char[] a="abc".dup; string b=a.idup; a[1]='X'; return cast(int)(b=="abc")*100+cast(int)(a=="aXc")*10+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
