long entry(int n) {
    int[] a=[n,2,3,4]; auto view=a[1..3];
    auto f=delegate(int x) { scope(exit) view[1]+=1; view[0]+=x; return view[0]; };
    int r=f(n); auto fresh=a.dup; fresh~=9;
    return r*10000+a[2]*1000+fresh.length*100+view.length;
}

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
