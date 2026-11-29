/+ outside /+ nested +/ outside +/
long entry(int n) { /* ordinary */ int a=0x20; // line
    return a+n+'A'+cast(int)'\n';
}

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
