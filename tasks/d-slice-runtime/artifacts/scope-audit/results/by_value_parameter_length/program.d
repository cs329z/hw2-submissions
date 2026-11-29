void shorten(int[] x) { x.length=1; } long entry(int n) { int[] a=[n,2,3]; shorten(a); return a.length; }
import std.stdio : writeln; import std.conv : to;
void main(string[] args) { writeln(entry(to!int(args[1]))); }
