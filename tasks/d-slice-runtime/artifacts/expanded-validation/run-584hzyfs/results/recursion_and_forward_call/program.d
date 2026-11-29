long entry(int n) { return triangular(n) + fib(n % 8); }
long triangular(int n) { if(n<=0) return 0; return n + triangular(n-1); }
long fib(int n) { if(n<2) return n; return fib(n-1)+fib(n-2); }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
