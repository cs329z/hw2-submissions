long entry(int n) { int[] a=[n,2,3]; auto b=a[1..3]; b[0]=9; return a[1]; }
import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
