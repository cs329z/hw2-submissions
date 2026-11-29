long entry(int n) {
    int[] a=[10,20,30,40,50,60]; auto b=a[1..$-1]; auto c=b[1..$];
    c[1]=n+7; return a[3]*1000 + b[2]*10 + c.length;
}

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
