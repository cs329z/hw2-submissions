long entry(int n) { string a="A\0BC"; auto b=a[1..$-1]; return a.length*10000+b.length*1000+cast(int)b[0]*100+cast(int)b[1]+n; }
