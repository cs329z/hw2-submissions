int invoke(int delegate(int) f,int x) { return f(2); }
long entry(int n) { int x=n; int inner(int a) { return x+a; } int r=invoke((int a) => inner(a),99); x+=10; return r*100+inner(3); }

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
