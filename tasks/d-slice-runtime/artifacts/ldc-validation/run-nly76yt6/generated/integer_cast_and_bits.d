long entry(int n) {
    long wide=4294967296L + n;
    int narrow=cast(int)wide;
    return (narrow << 3) + ((n | 3) & 7) + (n ^ 5) + cast(int)true;
}

import std.stdio : writeln;
import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
