int g; void work() { g+=3; return; } long answer() { return g; } long entry(int n) { work(); return answer()+n; }

import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
