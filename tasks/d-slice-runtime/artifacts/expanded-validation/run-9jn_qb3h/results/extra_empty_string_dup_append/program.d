long entry(int n) { string s=""; char[] a=s.dup; a~='\0'; a~='A'; return s.length*1000+a.length*100+cast(int)a[1]+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
