long entry(int n) {
    int x=0;
    bool a=false && ++x>0;
    bool b=true || ++x>0;
    bool c=n>2 && ++x>0;
    return x*100 + (a ? 7 : 3) + (b ? 11 : 19) + (c ? 1000 : 0);
}

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
