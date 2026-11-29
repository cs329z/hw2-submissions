"""Original behavioral programs, checked against LDC before freezing the pilot."""
INPUTS = [0, 1, 2, 3, 5, 8, 13]
CASES = []
def add(name, feature, source, inputs=None, error=False, public=False):
    CASES.append(dict(name=name, feature=feature, source=source.strip()+'\n',
                      inputs=INPUTS if inputs is None else inputs, error=error, public=public))

add('arithmetic_and_scopes','basics',r'''
int x=100;
long entry(int n) {
    int x = n + 3;
    long answer = (x * 7 - 2) / 3;
    { int y = 4; answer += y; }
    return answer * 10 + x;
}''',public=True)
add('integer_division_remainder','basics',r'''
long entry(int n) { int a = -n - 17; return (a / 5) * 100 + a % 5; }
''')
add('short_circuit_and_conditional','basics',r'''
long entry(int n) {
    int x=0;
    bool a=false && ++x>0;
    bool b=true || ++x>0;
    bool c=n>2 && ++x>0;
    return x*100 + (a ? 7 : 3) + (b ? 11 : 19) + (c ? 1000 : 0);
}''')
add('recursion_and_forward_call','functions',r'''
long entry(int n) { return triangular(n) + fib(n % 8); }
long triangular(int n) { if(n<=0) return 0; return n + triangular(n-1); }
long fib(int n) { if(n<2) return n; return fib(n-1)+fib(n-2); }
''')
add('loop_control','control',r'''
long entry(int n) {
    long s=0;
    for(int i=0;i<n+5;i++) { if(i%3==0) continue; if(i>9) break; s+=i; }
    int j=0; while(j<3) { s+=j; j++; }
    do { s+=2; j--; } while(j>0);
    return s;
}''')
add('integer_cast_and_bits','basics',r'''
long entry(int n) {
    long wide=4294967296L + n;
    int narrow=cast(int)wide;
    return (narrow << 3) + ((n | 3) & 7) + (n ^ 5) + cast(int)true;
}''')
add('comments_and_lexing','basics',r'''
/+ outside /+ nested +/ outside +/
long entry(int n) { /* ordinary */ int a=0x20; // line
    return a+n+'A'+cast(int)'\n';
}''')
add('dynamic_alias_write','slices',r'''
long entry(int n) {
    int[] a=[1,2,3,4];
    int[] b=a[1..3]; b[0]=n+10;
    return a[1]*100+b.length*10+a[2];
}''',public=True)
add('nested_slice_offsets','slices',r'''
long entry(int n) {
    int[] a=[10,20,30,40,50,60]; auto b=a[1..$-1]; auto c=b[1..$];
    c[1]=n+7; return a[3]*1000 + b[2]*10 + c.length;
}''')
add('empty_and_full_slices','slices',r'''
long entry(int n) {
    int[] a=[n,2,3]; auto e=a[$..$]; auto all=a[];
    all[0]+=4; return e.length*1000+all.length*100+a[0];
}''')
add('slice_bounds_evaluated_once','slices',r'''
int calls;
int lo(int n) { calls++; return n%2; }
int hi() { calls++; return 4; }
long entry(int n) {
    int[] a=[11,22,33,44,55]; auto b=a[lo(n)..hi()];
    return calls*1000+b.length*100+b[0];
}''')
add('returned_slice_alias','slices',r'''
int[] tail(int[] values) { return values[1..$]; }
long entry(int n) {
    int[] a=[1,2,3,4]; auto b=tail(a); b[1]=n+50;
    return a[2]*100+b[1]+b.length;
}''')
add('returned_heap_storage','slices',r'''
int[] make(int n) { int[] a=[n,n+1,n+2]; return a[1..$]; }
long entry(int n) { auto a=make(n); auto b=make(n+10); a[0]+=2; return a[0]*100+b[0]; }
''')
add('slice_descriptor_pass_by_value','arrays',r'''
void alter(int[] a) { a[0]+=10; a=a[1..$]; a[0]+=20; }
long entry(int n) { int[] a=[n,2,3]; alter(a); return a.length*1000+a[0]*10+a[1]; }
''')
add('slice_descriptor_ref_parameter','arrays',r'''
void trim(ref int[] a) { a=a[1..$-1]; }
long entry(int n) { int[] a=[n,2,3,4]; trim(a); a[0]+=n; return a.length*100+a[0]*10+a[1]; }
''')
add('static_array_value_copy','arrays',r'''
long entry(int n) { int[3] a=[n,2,3]; int[3] b=a; b[0]+=20; return a[0]*100+b[0]; }
''')
add('static_array_slice_alias','arrays',r'''
long entry(int n) { int[4] a=[n,2,3,4]; int[] b=a[1..$]; b[0]+=n; return a[1]*100+b.length; }
''')
add('dup_independence','arrays',r'''
long entry(int n) { int[] a=[n,2,3]; auto b=a.dup; b[0]+=5; a[1]+=7; return a[0]*1000+b[0]*100+b[1]*10+a[1]; }
''',public=True)
add('slice_fill','slices',r'''
long entry(int n) { int[] a=[1,2,3,4,5]; a[1..4]=n; return a[0]+a[1]*10+a[2]*100+a[3]*1000+a[4]*10000; }
''')
add('slice_copy_equal_length','slices',r'''
long entry(int n) { int[] a=[1,2,3,4]; int[] b=[n,n+1]; a[1..3]=b[]; b[0]=99; return a[0]+a[1]*10+a[2]*100+a[3]*1000; }
''')
add('append_and_concatenate','arrays',r'''
long entry(int n) { int[] a; a~=n; a~=[2,3]; auto b=a~[4,5]; b[0]+=10; return a[0]*10000+a.length*1000+b.length*100+b[0]; }
''')
add('resize_preserves_and_initializes','arrays',r'''
long entry(int n) { int[] a=[n,2]; a.length=5; int z=a[4]; a[3]=7; a.length=4; return a.length*1000+a[0]*100+a[3]*10+z; }
''')
add('array_content_equality','arrays',r'''
long entry(int n) { int[] a=[n,2]; auto b=a.dup; bool same=a==b; b[0]++; return (same ? 100 : 0)+(a!=b ? 10 : 0)+(a[1..$]==[2] ? 1 : 0); }
''')
add('foreach_value_vs_ref','iteration',r'''
long entry(int n) { int[] a=[n,2,3]; foreach(v;a) { v+=10; } foreach(ref v;a) { v+=2; } return a[0]*100+a[1]*10+a[2]; }
''')
add('foreach_index_reverse','iteration',r'''
long entry(int n) { int[] a=[n,2,3,4]; long s=0; foreach_reverse(i,v;a) { s=s*10+cast(long)i+v; } return s; }
''')
add('foreach_range_reverse','iteration',r'''
long entry(int n) { long s=0; foreach(i;1..n+2) { s+=i; } foreach_reverse(i;0..4) { s=s*10+i; } return s; }
''')
add('string_length_zero_and_slice','strings',r'''
long entry(int n) { string a="A\0BC"; auto b=a[1..$-1]; return a.length*10000+b.length*1000+cast(int)b[0]*100+cast(int)b[1]+n; }
''',public=True)
add('string_concat_content','strings',r'''
long entry(int n) { string a="ab"; string b=a~"cd"; a~="X"; return (b=="abcd" ? 1000 : 0)+(a=="abX" ? 100 : 0)+(b[1..3]=="bc" ? 10 : 0)+n; }
''')
add('utf8_byte_length','strings',r'''
long entry(int n) { string a="é猫"; return a.length*10000+cast(int)a[0]*100+cast(int)a[1]+n; }
''')
add('string_dup_idup','strings',r'''
long entry(int n) { string s="cat"; char[] a=s.dup; a[0]='b'; string t=a.idup; a[1]='u'; return (s=="cat" ? 1000 : 0)+(t=="bat" ? 100 : 0)+(a=="but" ? 10 : 0)+n; }
''')
add('function_returns_string','strings',r'''
string part(string s,int n) { return s[n%3..$]; }
long entry(int n) { auto a=part("abcdef",n); return a.length*100+cast(int)a[0]; }
''')
add('closure_escape_and_independence','closures',r'''
int delegate(int) make(int bias) { return (int x) => x+bias; }
long entry(int n) { auto a=make(n); auto b=make(n+10); return a(3)*100+b(3); }
''',public=True)
add('closure_mutable_capture','closures',r'''
int delegate(int) counter(int x) { return delegate(int delta) { x+=delta; return x; }; }
long entry(int n) { auto a=counter(n); int x=a(2); int y=a(3); return x*100+y; }
''')
add('closure_observes_outer_updates','closures',r'''
long entry(int n) { int x=n; auto f=(int v) => x+v; x+=10; return f(2); }
''')
add('nested_function_lexical_binding','closures',r'''
int invoke(int delegate(int) f,int x) { return f(2); }
long entry(int n) { int x=n; int inner(int a) { return x+a; } int r=invoke((int a) => inner(a),99); x+=10; return r*100+inner(3); }
''')
add('delegate_argument','closures',r'''
int twice(int delegate(int) f,int x) { return f(f(x)); }
long entry(int n) { int bias=n+1; return twice((int x) => x+bias,3); }
''')
add('closure_shares_array_storage','closures',r'''
int delegate(int) maker(int[] a) { return delegate(int x) { a[0]+=x; return a[0]; }; }
long entry(int n) { int[] a=[n,2]; auto f=maker(a[0..1]); int x=f(4); return x*100+a[0]; }
''')
add('scalar_ref_parameter','functions',r'''
void inc(ref int x,int by) { x+=by; }
long entry(int n) { int x=n; inc(x,3); int[] a=[1,2]; inc(a[1],x); return x*100+a[1]; }
''')
add('scope_exit_lifo','cleanup',r'''
long trace;
void hit(int n) { trace=trace*10+n; }
long entry(int n) { { scope(exit) hit(1); scope(exit) hit(2); hit(3); } return trace+n; }
''',public=True)
add('scope_return_value_saved','cleanup',r'''
int trace;
int work(int n) { int x=n+3; scope(exit) { trace=x; x=99; } return x; }
long entry(int n) { int r=work(n); return r*100+trace; }
''')
add('scope_exit_nested_return','cleanup',r'''
long trace;
int f(int n) { scope(exit) trace=trace*10+1; { scope(exit) trace=trace*10+2; if(n%2==0) return n; } return n+1; }
long entry(int n) { int r=f(n); return trace*100+r; }
''')
add('scope_continue_break','cleanup',r'''
long trace;
long entry(int n) { for(int i=0;i<4;i++) { scope(exit) trace=trace*10+i+1; if(i==0) continue; if(i==2) break; } return trace+n; }
''')
add('scope_do_while_continue','cleanup',r'''
long entry(int n) { int i=0; long s=0; do { scope(exit) s=s*10+i; ++i; if(i==1) continue; } while(i<3); return s+n; }
''')
add('unreached_scope_guard','cleanup',r'''
long trace;
int f(int n) { if(n%2==0) return 1; scope(exit) trace+=10; return 2; }
long entry(int n) { int r=f(n); return trace+r; }
''')
add('cleanup_on_slice_return','interactions',r'''
int[] f(int[] a,int n) { scope(exit) a[1]=n+20; return a[1..$]; }
long entry(int n) { int[] a=[1,2,3]; auto b=f(a,n); return b[0]*100+a[1]; }
''')
add('closure_cleanup_and_resize','interactions',r'''
long entry(int n) {
    int[] a=[n,2,3,4]; auto view=a[1..3];
    auto f=delegate(int x) { scope(exit) view[1]+=1; view[0]+=x; return view[0]; };
    int r=f(n); auto fresh=a.dup; fresh~=9;
    return r*10000+a[2]*1000+fresh.length*100+view.length;
}''')
add('nested_loops_cleanup_targets','interactions',r'''
long entry(int n) {
    long s=0;
    for(int i=0;i<3;i++) {
        scope(exit) s+=100;
        for(int j=0;j<3;j++) { scope(exit) s+=j+1; if(j==1) break; }
        if(i==1) continue; s+=n;
    }
    return s;
}''')
add('fresh_global_state_per_call','functions',r'''
int count;
long entry(int n) { count++; return count*100+n; }
''')
add('index_bounds_failure','errors',r'''
long entry(int n) { int[] a=[1,2,3]; return a[a.length+n]; }
''',error=True)
add('slice_bounds_failure','errors',r'''
long entry(int n) { int[] a=[1,2,3]; auto b=a[1..a.length+1+n]; return b.length; }
''',error=True)
add('reversed_slice_failure','errors',r'''
long entry(int n) { int[] a=[1,2,3]; auto b=a[2..1]; return b.length; }
''',error=True)
add('assert_failure','errors',r'''
long entry(int n) { assert(n<0); return 0; }
''',error=True)
add('missing_expression','errors',r'''
long entry(int n) { return n + ; }
''',inputs=[0],error=True)
