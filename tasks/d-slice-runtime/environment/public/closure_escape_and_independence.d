int delegate(int) make(int bias) { return (int x) => x+bias; }
long entry(int n) { auto a=make(n); auto b=make(n+10); return a(3)*100+b(3); }
