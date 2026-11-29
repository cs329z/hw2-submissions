long entry(int n) { char[] a="abc".dup; auto b=a[1..$]; b[0]='X'; return cast(int)(a=="aXc")*100+b.length+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
