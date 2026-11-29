int x=100;
long entry(int n) {
    int x = n + 3;
    long answer = (x * 7 - 2) / 3;
    { int y = 4; answer += y; }
    return answer * 10 + x;
}

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
