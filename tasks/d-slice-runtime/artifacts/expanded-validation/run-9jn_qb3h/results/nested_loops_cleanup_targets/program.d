long entry(int n) {
    long s=0;
    for(int i=0;i<3;i++) {
        scope(exit) s+=100;
        for(int j=0;j<3;j++) { scope(exit) s+=j+1; if(j==1) break; }
        if(i==1) continue; s+=n;
    }
    return s;
}

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
