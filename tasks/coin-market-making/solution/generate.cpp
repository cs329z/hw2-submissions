// Precompute optimal posted-price continuations, not a global game optimum.
#include <algorithm>
#include <iostream>
#include <map>
#include <string>
#include <vector>
using namespace std;
constexpr int M = 42;
struct Entry { double value = -1; int price = 0, size = 0; };
vector<Entry> memo(11 * M * M * M);
size_t index_of(int h, int l, int u, int n) {
    return ((h * M + l) * M + u) * M + n;
}

// Unknown integer willingness-to-pay w is uniform on [l,u]. A margin p
// trades iff w > p. Unfilled offers consume a decision, accepted offers
// also consume inventory. Enumerate every allowed useful size, not just 1.
double posted(int h, int l, int u, int n) {
    if (h == 0 || n == 0 || u <= 0) return 0;
    Entry &e = memo[index_of(h,l,u,n)];
    if (e.value >= 0) return e.value;
    e = {double(n) * max(0,l-1), max(0,l-1), n};
    for (int p = max(1,l); p < u; ++p) {
        double yes = double(u-p)/(u-l+1);
        double rejected = posted(h-1,l,p,n);
        for (int q=1; q<=n; ++q) {
            double v = yes*(p*q+posted(h-1,p+1,u,n-q))+(1-yes)*rejected;
            if (v > e.value+1e-9) e = {v,p,q};
        }
    }
    return e.value;
}

struct BothEntry { double value=-1; int bid=0, ask=40, size=1; };
BothEntry both_memo[11][41][41];
// Alternative 6/34 opening: after only a bid fill V=5 and theta<=34.
// Values below 6 shared the initial lot: mean remaining volume is 39.5.
// Restrict low-side offers to liquidating all available volume; this is
// a feasible strategy family, not a claim of globally optimal control.
double both(int h,int l,int u) {
    if (h==0 || l>u) return 0;
    if (l>=5) return posted(h,l-5,u-5,40);
    auto &e=both_memo[h][l][u];
    if(e.value>=0) return e.value;
    e.value=0;
    for(int b=0;b<=5;++b) for(int a=6;a<=40;++a) {
        int nb=max(0,min(u,b-1)-l+1), na=max(0,u-max(l,a+1)+1);
        int nl=max(l,b), nu=min(u,a), nn=max(0,nu-nl+1);
        double buy=nb*39.5*(5-b), no=nn*both(h-1,nl,nu), sell=0;
        int bestq=1;
        if(na) for(int q=1;q<=40;++q) {
            double x=na*((a-5)*q+posted(h-1,max(l,a+1)-5,u-5,40-q));
            if(x>sell){sell=x;bestq=q;}
        }
        double x=(buy+sell+no)/(u-l+1);
        if(x>e.value+1e-9) e={x,b,a,bestq};
    }
    return e.value;
}

map<string,vector<int>> post_table, both_table;
string key(int h,int l,int u,int n=-1) {
    return to_string(h)+","+to_string(l)+","+to_string(u)+(n<0?"":","+to_string(n));
}
void collect_post(int h,int l,int u,int n) {
    if(h==0 || n==0 || u<=1 || posted(h,l,u,n)<=0) return;
    string k=key(h,l,u,n);
    if(post_table.count(k)) return;
    auto e=memo[index_of(h,l,u,n)];
    post_table[k]={e.price,e.size};
    if(e.price>=l) collect_post(h-1,l,e.price,n);
    collect_post(h-1,max(l,e.price+1),u,n-e.size);
}
void collect_both(int h,int l,int u) {
    if(h==0 || l>u) return;
    if(l>=5){collect_post(h,l-5,u-5,40);return;}
    string k=key(h,l,u);
    if(both_table.count(k))return;
    double value=both(h,l,u);
    auto e=both_memo[h][l][u];
    both_table[k]={e.bid,e.ask,e.size};
    if(value<=0)return;
    if(u>e.ask)collect_post(h-1,max(l,e.ask+1)-5,u-5,40-e.size);
    collect_both(h-1,max(l,e.bid),min(u,e.ask));
}
void output(const map<string,vector<int>>& table) {
    cout<<"{";bool first=true;
    for(const auto &[k,v]:table){
        if(!first)cout<<",";first=false;
        cout<<"\""<<k<<"\":[";
        for(size_t i=0;i<v.size();++i){if(i)cout<<",";cout<<v[i];}
        cout<<"]";
    }
    cout<<"}";
}
int main(){
    collect_post(8,0,29,40);
    collect_post(7,0,29,40);
    collect_both(9,0,34);
    cout<<"{\"posted\":";output(post_table);
    cout<<",\"both\":";output(both_table);cout<<"}\n";
}
