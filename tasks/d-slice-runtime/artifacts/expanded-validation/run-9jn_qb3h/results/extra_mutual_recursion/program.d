int even(int x) { if(x==0) return 1; return odd(x-1); } int odd(int x) { if(x==0) return 0; return even(x-1); } long entry(int n) { return even(n)*10+odd(n); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
