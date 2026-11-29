int calls;
int lo(int n) { calls++; return n%2; }
int hi() { calls++; return 4; }
long entry(int n) {
    int[] a=[11,22,33,44,55]; auto b=a[lo(n)..hi()];
    return calls*1000+b.length*100+b[0];
}

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
