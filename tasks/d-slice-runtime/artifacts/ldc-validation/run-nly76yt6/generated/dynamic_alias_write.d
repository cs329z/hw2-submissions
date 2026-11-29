long entry(int n) {
    int[] a=[1,2,3,4];
    int[] b=a[1..3]; b[0]=n+10;
    return a[1]*100+b.length*10+a[2];
}

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
