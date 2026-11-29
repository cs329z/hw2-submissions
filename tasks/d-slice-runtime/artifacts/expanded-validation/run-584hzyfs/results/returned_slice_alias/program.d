int[] tail(int[] values) { return values[1..$]; }
long entry(int n) {
    int[] a=[1,2,3,4]; auto b=tail(a); b[1]=n+50;
    return a[2]*100+b[1]+b.length;
}

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
