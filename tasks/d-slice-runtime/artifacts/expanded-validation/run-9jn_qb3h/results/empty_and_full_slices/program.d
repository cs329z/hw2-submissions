long entry(int n) {
    int[] a=[n,2,3]; auto e=a[$..$]; auto all=a[];
    all[0]+=4; return e.length*1000+all.length*100+a[0];
}

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
