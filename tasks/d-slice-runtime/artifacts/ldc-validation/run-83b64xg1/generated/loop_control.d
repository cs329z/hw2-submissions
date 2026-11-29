long entry(int n) {
    long s=0;
    for(int i=0;i<n+5;i++) { if(i%3==0) continue; if(i>9) break; s+=i; }
    int j=0; while(j<3) { s+=j; j++; }
    do { s+=2; j--; } while(j>0);
    return s;
}

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
