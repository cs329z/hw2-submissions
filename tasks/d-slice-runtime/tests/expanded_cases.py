"""Additional, requirement-mapped cases. All expected outcomes come from LDC.

The original cases.py and the previous model submission remain unchanged.
These are deterministic coverage tests, not a random estimate of correctness.
"""
CASES=[]
DEFAULT=[0,1,2,7,13,0]
SIGNED=[-13,-3,-1,0,1,3,13]
def add(name,feature,requirement,source,inputs=None,error=False):
    CASES.append(dict(name='extra_'+name,feature=feature,requirement=requirement,
                      source=source.strip()+'\n',inputs=DEFAULT if inputs is None else inputs,
                      error=error,public=False))
def body(name,feature,requirement,code,inputs=None,error=False):
    add(name,feature,requirement,'long entry(int n) { '+code+' }',inputs,error)

# Lexical elements and ordinary expression semantics.
add('module_and_empty_statements','lexical','Optional simple module; empty statements and whitespace.',
    'module script; long entry(int n) { ; ; { } return n+1; }',SIGNED)
add('nested_comments_three_levels','lexical','Nested /+ +/ comments do not terminate at an inner level.',
    '/+ a /+ b /+ c +/ d +/ e +/ long entry(int n) { return n/+ x +/+2; }',SIGNED)
body('comment_markers_in_string','lexical','Comment markers inside strings are data.',
     'string s="/*x*/ // /+z+/"; return s.length*100+cast(int)s[0]+n;')
body('escaped_quote_and_backslash','lexical','Escaped quotes, backslash, newline, tab and zero byte.',
     r'''string s="a\"\\\n\t\0z"; return s.length*10000+cast(int)s[1]*100+cast(int)s[2]+n;''')
body('character_escapes','lexical','Character literals and escapes have code-unit values.',
     r'''return cast(int)'\n'*10000+cast(int)'\t'*100+cast(int)'\\'+cast(int)'\''+n;''')
body('identifier_keyword_prefixes','lexical','Identifiers containing keyword prefixes remain identifiers.',
     'int returned=n; int integer=2; int foreachValue=3; return returned+integer+foreachValue;',SIGNED)
body('hex_and_long_literals','numbers','Hexadecimal and decimal long literals.',
     'long x=0x100000000L; long y=4000000000L; return x-y+n;',SIGNED)
body('operator_precedence','numbers','Arithmetic, shifts and parentheses preserve D precedence.',
     'return 2+3*4+(20-2)/3+(1<<3)+(17%5)+n;',SIGNED)
body('unary_and_bitwise','numbers','Unary plus/minus/not/complement and bitwise operations.',
     'int x=n; return (+x)*100+(-x)*10+(~x & 15)+(x^3)+(x|4);',SIGNED)
for denominator in (-5,5):
    body('division_sign_'+str(denominator).replace('-','neg'),'numbers','Division truncates toward zero; remainder follows numerator sign.',
         f'return (n/{denominator})*100+n%{denominator};',SIGNED)
body('relational_equalities','numbers','All comparison operators, with equal/negative/positive inputs.',
     'return cast(int)(n<0)+cast(int)(n<=0)*2+cast(int)(n>0)*4+cast(int)(n>=0)*8+cast(int)(n==0)*16+cast(int)(n!=0)*32;',SIGNED)
body('logical_values_are_boolean','numbers','Logical operators return Boolean results rather than operand values.',
     'return cast(int)(n&&7)*100+cast(int)(n||9)*10+cast(int)!n;',SIGNED)
body('short_circuit_skips_error','numbers','Unselected logical operands are not evaluated.',
     'int[] a=[]; bool x=false && a[0]>0; bool y=true || a[0]>0; return cast(int)x*10+cast(int)y+n;')
body('ternary_skips_error','numbers','Only the selected conditional-expression branch is evaluated.',
     'int[] a=[]; return n>=0 ? n+7 : a[0];')
body('ternary_associativity','numbers','Nested ternary conditions and expression precedence.',
     'return n<0 ? 11 : n==0 ? 22 : 33;',SIGNED)
body('prefix_postfix_values','numbers','Prefix/postfix values, using separate sequenced statements.',
     'int x=n; int a=++x; int b=x--; int c=--x; int d=x++; return a*1000+b*100+c*10+d;',SIGNED)
body('compound_arithmetic','numbers','Compound +,-,*,/, and % assignments.',
     'int x=n+20; x+=3; x-=1; x*=3; x/=2; x%=17; return x;',SIGNED)
body('int_narrow_low_bits','numbers','Explicit narrowing retains low 32 bits and signed interpretation.',
     'long x=4294967296L+n; return cast(int)x;',SIGNED)
body('int_narrow_sign_bit','numbers','Explicit int narrowing at the sign boundary.',
     'long x=2147483648L+n; return cast(int)x;',[0,1,2,17])
body('char_narrow_unsigned','numbers','Explicit char narrowing yields unsigned byte values.',
     'return cast(int)cast(char)(256+n);',[-257,-1,0,1,255,256,511])
body('bool_cast','numbers','Explicit bool conversion normalizes integers.',
     'return cast(int)cast(bool)n;',SIGNED)
body('size_t_small_values','numbers','size_t values in the common, non-overflowing range.',
     'size_t x=cast(size_t)(n+20); return cast(long)x+3;',SIGNED)
body('long_precision_division','numbers','Long integer division must not round through floating point.',
     'long x=9007199254740993L+n; return x/3;',[0,1,2,3,7,17])
body('long_precision_remainder','numbers','Long remainder must preserve all integer bits.',
     'long x=9007199254740993L+n; return x%7;',[0,1,2,3,7,17])

# Function binding, independent invocations and references.
add('zero_argument_function','functions','Zero-argument functions and void return.',
    'int g; void work() { g+=3; return; } long answer() { return g; } long entry(int n) { work(); return answer()+n; }')
add('mutual_recursion','functions','Forward calls and mutually recursive functions.',
    'int even(int x) { if(x==0) return 1; return odd(x-1); } int odd(int x) { if(x==0) return 0; return even(x-1); } long entry(int n) { return even(n)*10+odd(n); }')
add('nested_calls_forward_global','functions','A nested helper can call a later-declared top-level function.',
    'long entry(int n) { int helper(int x) { return later(x); } return helper(n); } int later(int x) { return x+7; }')
add('nested_recursive_helper','functions','A nested function can call itself recursively.',
    'long entry(int n) { int sum(int x) { return x==0 ? 0 : x+sum(x-1); } return sum(n); }')
add('scalar_value_parameter','functions','By-value scalar assignments do not change the caller.',
    'int f(int x) { x+=10; return x; } long entry(int n) { int x=n; int y=f(x); return x*100+y; }',SIGNED)
add('ref_same_variable_twice','references','Two ref parameters can alias the same storage.',
    'void f(ref int x,ref int y) { x=7; y+=x; } long entry(int n) { int x=n; f(x,x); return x; }')
add('ref_last_array_element','references','An indexed lvalue is a valid ref argument.',
    'void f(ref int x) { x+=9; } long entry(int n) { int[] a=[1,n]; f(a[$-1]); return a[1]; }')
add('ref_nested_slice_element','references','A nested slice element remains an assignable reference.',
    'void f(ref int x) { x+=7; } long entry(int n) { int[] a=[1,n,3]; f(a[1..$][0]); return a[1]; }')
add('ref_index_evaluated_once','references','Evaluate the ref-argument index once.',
    'int calls; int idx() { calls++; return 1; } void f(ref int x) { x+=3; x+=4; } long entry(int n) { int[] a=[n,2]; f(a[idx()]); return calls*100+a[1]; }')
add('ref_alias_visibility','references','Reference aliases see each other during a call.',
    'long f(ref int x,ref int y) { x=9; return y; } long entry(int n) { int[] a=[n]; return f(a[0],a[0]); }')
add('global_state_repeat_calls','state','Fresh scalar globals on every evaluate invocation.',
    'int g; long entry(int n) { g+=n+1; return g; }',[2,2,0,2,7,0])
add('global_array_repeat_calls','state','Fresh dynamic-array globals on repeated invocations.',
    'int[] g; long entry(int n) { g~=n; return g.length*100+g[0]; }',[2,2,0,2,7,0])

# Array descriptors, static copies, resizing and zero/one-element boundaries.
body('default_empty_array','arrays','A default dynamic array is empty and can be appended to.',
     'int[] a; int before=cast(int)a.length; a~=n; return before*100+a.length*10+a[0];')
body('null_empty_array','arrays','null denotes an empty dynamic array.',
     'int[] a=null; int[] b=[]; return cast(int)(a==b)*100+a.length+n;')
body('static_zero_array','arrays','Zero-length static arrays and empty views.',
     'int[0] a; int[] b=a[]; return a.length*100+b.length+n;')
body('static_one_default','arrays','Static integer elements are zero-initialized.',
     'int[1] a; return a[0]*100+a.length+n;')
body('descriptor_copy_length','descriptors','Dynamic-array assignment copies the descriptor.',
     'int[] a=[n,2,3]; int[] b=a; b.length=1; return a.length*10+b.length;')
body('descriptor_reassignment_length','descriptors','Copy descriptors on assignment after declaration too.',
     'int[] a=[n,2,3]; int[] b=[]; b=a; b.length=0; return a.length*10+b.length;')
body('descriptor_append','descriptors','Append changes only the receiving descriptor length.',
     'int[] a=[n,2]; auto b=a; b~=9; return a.length*10+b.length;')
body('empty_descriptor_append','descriptors','Copying an empty descriptor does not share its length.',
     'int[] a=[]; auto b=a; b~=n; return a.length*10+b.length;')
add('parameter_length_local','descriptors','By-value array parameter descriptor changes stay local.',
    'void f(int[] a) { a.length=1; } long entry(int n) { int[] a=[n,2,3]; f(a); return a.length; }')
add('parameter_append_local','descriptors','By-value append does not change caller length.',
    'void f(int[] a) { a~=9; } long entry(int n) { int[] a=[n,2]; f(a); return a.length; }')
add('ref_parameter_length','descriptors','ref array parameters update the caller descriptor.',
    'void f(ref int[] a) { a.length=1; } long entry(int n) { int[] a=[n,2,3]; f(a); return a.length*10+a[0]; }')
add('ref_parameter_append','descriptors','ref array append updates the caller descriptor.',
    'void f(ref int[] a,int n) { a~=n; } long entry(int n) { int[] a=[1,2]; f(a,n); return a.length*10+a[2]; }')
add('returned_descriptor_copy','descriptors','An array returned by value has an independent descriptor.',
    'int[] f(int[] a) { return a; } long entry(int n) { int[] a=[n,2,3]; auto b=f(a); b.length=1; return a.length*10+b.length; }')
body('descriptor_ternary_copy','descriptors','Assigning a selected array value copies its descriptor.',
     'int[] a=[n,2,3]; int[] b=[4,5]; auto c=n%2==0 ? a : b; c.length=0; return a.length*10+b.length;')
body('resize_zero_then_append','arrays','Resize to zero and append.',
     'int[] a=[1,2,3]; a.length=0; a~=n; return a.length*100+a[0];')
body('shrink_then_regrow_zero_init','arrays','Regrown integer elements are initialized, not stale.',
     'int[] a=[n,22,33]; a.length=1; a.length=3; return a[0]*100+a[1]*10+a[2];')
body('grow_empty_array','arrays','Growing a default array initializes every element.',
     'int[] a; a.length=3; return a[0]*100+a[1]*10+a[2]+n;')
body('resize_same_length','arrays','Assigning the existing length preserves values.',
     'int[] a=[n,2,3]; a.length=a.length; return a[0]*100+a[1]*10+a[2];')
body('static_assignment_preserves_views','arrays','Static-array assignment updates its storage in place.',
     'int[3] a=[1,2,3]; int[] v=a[]; a=[n,5,6]; return v[0]*100+v[1]*10+a[2];')
body('static_assignment_copy_again','arrays','Static assignment after declaration copies elements.',
     'int[2] a=[n+1,2]; int[2] b=[3,4]; b=a; b[0]=9; return a[0]*10+b[0];')
add('static_parameter_copy','arrays','Static arrays passed by value copy elements.',
    'int f(int[2] a) { a[0]=9; return a[0]; } long entry(int n) { int[2] a=[n,2]; int x=f(a); return a[0]*100+x; }')
body('static_dup_independence','arrays','Static array .dup has separate storage.',
     'int[2] a=[n,2]; auto b=a.dup; b[0]=9; return a[0]*100+b[0];')
body('array_self_concat','arrays','Self-append copies elements before mutating the destination.',
     'int[] a=[n,2]; a~=a; return a.length*1000+a[0]*100+a[2]*10+a[3];')
body('concat_independent_storage','arrays','Concatenation allocates independent result elements.',
     'int[] a=[n,2]; int[] b=[3,4]; auto c=a~b; c[0]=9; c[2]=8; return a[0]*100+b[0]*10+c.length;')
body('concat_empty_both_sides','arrays','Empty-array concatenation on either side.',
     'int[] e=[]; int[] a=[n]; auto b=e~a; auto c=a~e; return b.length*100+c.length*10+b[0]+c[0];')
body('array_equality_lengths','arrays','Content equality considers different lengths.',
     'int[] a=[n,2]; int[] b=[n]; return cast(int)(a==b)*100+cast(int)(a!=b)*10+cast(int)(a==a.dup);')

# Systematic valid slice endpoints on a three-element array, including empty ones.
for lo in range(4):
    for hi in range(lo,4):
        body(f'slice_bounds_{lo}_{hi}','slice-boundaries','All valid endpoints on length three: empty, whole, singleton, and proper subviews.',
             f'int[] a=[n,2,3]; auto b=a[{lo}..{hi}]; long s=0; foreach(v;b) {{ s=s*10+v; }} return b.length*1000+s;')
body('nested_empty_slice','slice-boundaries','Empty nested views retain valid offset and length.',
     'int[] a=[n,2,3,4]; auto b=a[1..3]; auto c=b[1..1]; return c.length*100+b.length;')
body('slice_of_empty','slice-boundaries','Slice an empty/default array at 0..0.',
     'int[] a; auto b=a[0..0]; auto c=b[]; return c.length+n;')
body('full_slice_descriptor_independent','descriptors','Full slicing produces an independent descriptor sharing elements.',
     'int[] a=[n,2,3]; auto b=a[]; b.length=1; b[0]+=2; return a.length*100+a[0]*10+b.length;')
body('nested_slice_dup','slices','Copying a nested view copies only its visible elements.',
     'int[] a=[n,2,3,4,5]; auto b=a[1..$][1..3].dup; b[0]=9; return a[2]*100+b[0]*10+b.length;')
body('slice_copy_same_storage_disjoint','slices','Non-overlapping copy between views of the same backing array.',
     'int[] a=[n,2,3,4]; a[0..2]=a[2..4]; return a[0]*1000+a[1]*100+a[2]*10+a[3];')
body('empty_slice_fill_copy','slices','Empty fills and copies are valid no-ops.',
     'int[] a=[n,2]; int[] b=[]; a[1..1]=9; a[0..0]=b[]; return a[0]*10+a[1];')
add('fill_rhs_once','slices','Evaluate scalar fill RHS once.',
    'int calls; int f(int n) { calls++; return n; } long entry(int n) { int[] a=[1,2,3]; a[]=f(n); return calls*1000+a[0]*100+a[1]*10+a[2]; }')
add('index_expression_once','slices','Evaluate indexing side effects once.',
    'int calls; int f() { calls++; return 1; } long entry(int n) { int[] a=[n,2,3]; a[f()]+=5; return calls*100+a[1]; }')
body('dollar_nested_index','slices','Nested indexing uses the innermost array length for $.',
     'int[] a=[n,11,22,33]; int[] b=[0,2]; return a[b[$-1]];')
add('returned_array_dollar','slices','Indexing a function result supports $ and evaluates the function once.',
    'int calls; int[] make(int n) { calls++; return [n,2,3]; } long entry(int n) { int x=make(n)[$-1]; return calls*100+x; }')

# Strings are immutable byte sequences; mutable copies have separate storage.
body('empty_strings','strings','Empty/default strings, equality and zero-length views.',
     'string a; string b=""; return cast(int)(a==b)*100+a[0..0].length+b[].length+n;')
body('string_single_byte','strings','Single-byte strings and empty suffix at $.',
     'string a="X"; return a.length*1000+cast(int)a[0]*10+a[$..$].length+n;')
body('string_zero_middle_end','strings','Embedded zero bytes do not terminate strings.',
     r'''string s="\0A\0"; return s.length*1000+cast(int)s[0]*100+cast(int)s[1]+cast(int)s[2]+n;''')
body('utf8_four_byte_character','strings','UTF-8 length and indexing use bytes, including four-byte characters.',
     'string s="🙂x"; return s.length*1000+cast(int)s[0]*10+cast(int)s[$-1]+n;')
body('utf8_partial_byte_slice','strings','Slices are byte views and need not align with Unicode characters.',
     'string s="é猫"; auto t=s[1..3]; return t.length*10000+cast(int)t[0]*100+cast(int)t[1]+n;')
body('nested_string_slices','strings','Nested string offsets and empty slices.',
     'string s="abcdef"; auto t=s[1..$-1][1..3]; return cast(int)t[0]*100+cast(int)t[1]+t[$..$].length+n;')
body('string_assignment_rebinding','strings','String variable rebinding does not affect another variable.',
     'string a="abc"; string b=a; b=b[1..$]~"x"; return cast(int)(a=="abc")*100+cast(int)(b=="bcx")*10+n;')
body('string_empty_concat','strings','String concatenation with empty operands.',
     'string s="ab"; auto a=""~s; auto b=s~""; return cast(int)(a==b)*100+a.length*10+n;')
body('string_self_append','strings','String self-concatenation and original variable independence.',
     'string s="ab"; string old=s; s~=s; return cast(int)(old=="ab")*100+cast(int)(s=="abab")*10+n;')
body('string_dup_of_slice','strings','Dup of a string slice copies only the selected bytes.',
     'string s="abcd"; char[] b=s[1..3].dup; b[0]=\'X\'; return cast(int)(s=="abcd")*100+cast(int)(b=="Xc")*10+n;')
body('string_idup_is_snapshot','strings','idup remains unchanged after the mutable buffer is edited.',
     'char[] a="abc".dup; string b=a.idup; a[1]=\'X\'; return cast(int)(b=="abc")*100+cast(int)(a=="aXc")*10+n;')
body('mutable_string_slice_alias','strings','Slices of char[] share element storage.',
     'char[] a="abc".dup; auto b=a[1..$]; b[0]=\'X\'; return cast(int)(a=="aXc")*100+b.length+n;')
body('empty_string_dup_append','strings','Mutable copy of empty string can append zero and ordinary bytes.',
     r'''string s=""; char[] a=s.dup; a~='\0'; a~='A'; return s.length*1000+a.length*100+cast(int)a[1]+n;''')
add('string_value_parameter','strings','String-by-value parameter rebinding stays local.',
    'void f(string s) { s=s[1..$]~"Z"; } long entry(int n) { string s="abc"; f(s); return cast(int)(s=="abc")*100+n; }')
add('string_ref_parameter','strings','ref string parameters can rebind the caller.',
    'void f(ref string s) { s=s[1..$]~"Z"; } long entry(int n) { string s="abc"; f(s); return cast(int)(s=="bcZ")*100+n; }')
add('string_return_concat','strings','Returned strings remain valid after the helper returns.',
    'string f(string s) { string t=s[1..$]~"Q"; return t; } long entry(int n) { string x=f("abc"); return cast(int)(x=="bcQ")*100+n; }')

# Loop endpoints, control transfers and actual reference aliases.
body('empty_while_for','control','Zero-iteration while/for loops do not execute the body.',
     'long x=0; while(false) { x+=100; } for(int i=2;i<2;i++) { x+=10; } return x+n;')
body('do_runs_once','control','do/while executes its body before testing a false condition.',
     'long x=0; do { x++; } while(false); return x+n;')
body('for_missing_clauses','control','A for loop may omit initializer, condition and increment.',
     'int x=0; for(;;) { x++; if(x==3) break; } return x+n;')
body('nested_break_targets','control','Inner break does not break an enclosing loop.',
     'long x=0; for(int i=0;i<3;i++) { for(int j=0;j<4;j++) { x++; if(j==1) break; } x+=10; } return x+n;')
body('continue_runs_increment','control','for continue still executes the increment expression.',
     'long x=0; for(int i=0;i<5;i++) { if(i%2==0) continue; x+=i; } return x+n;')
body('do_continue_checks_condition','control','do/while continue proceeds to the condition.',
     'int x=0; do { x++; continue; } while(x<3); return x+n;')
body('nested_if_else_braces','control','Explicitly braced nested conditionals select the intended branch.',
     'int x=0; if(n>=0) { if(n==0) x=1; else x=2; } return x;',SIGNED)
body('foreach_empty_array','iteration','Empty aggregate iteration executes zero bodies.',
     'int[] a=[]; long s=0; foreach(v;a) { s+=100; } foreach_reverse(v;a) { s+=10; } return s+n;')
body('foreach_singleton_reverse','iteration','Reverse iteration over a singleton includes index zero.',
     'int[] a=[n]; long s=0; foreach_reverse(i,v;a) { s=cast(long)i*100+v; } return s;')
body('foreach_typed_index_value','iteration','Explicitly typed index/value iteration.',
     'int[] a=[n,2,3]; long s=0; foreach(size_t i,int v;a) { s+=cast(long)i*10+v; } return s;')
body('foreach_reverse_slice_indices','iteration','Indices start at zero for the current sliced view.',
     'int[] a=[99,n,2,3,88]; auto b=a[1..4]; long s=0; foreach_reverse(i,v;b) { s=s*10+cast(long)i+v; } return s;')
body('empty_and_reversed_ranges','iteration','Equal or reversed range bounds produce zero iterations.',
     'long s=0; foreach(i;3..3) { s++; } foreach(i;4..1) { s++; } foreach_reverse(i;4..1) { s++; } return s+n;')
body('negative_range_bounds','iteration','Signed ranges include negative endpoints and exclude the upper bound.',
     'long s=0; foreach(int i;-3..2) { s=s*10+i; } return s+n;')
body('reverse_negative_range','iteration','Reverse signed ranges decrement before the first body.',
     'long s=0; foreach_reverse(int i;-3..2) { s=s*10+i; } return s+n;')
add('range_bounds_once','iteration','Both range bounds are evaluated once.',
    'int calls; int lo() { calls++; return 0; } int hi() { calls++; return 3; } long entry(int n) { long s=0; foreach(i;lo()..hi()) { s+=i; } return calls*100+s+n; }')
body('range_bound_variable_changed','iteration','Changing a bound variable in the body does not extend the range.',
     'int hi=3; long s=0; foreach(i;0..hi) { hi=0; s+=i; } return s+n;')
body('foreach_ref_immediate_visibility','references','Writes through ref iteration are visible immediately.',
     'int[] a=[n]; long r=0; foreach(ref x;a) { x=9; r=a[0]; } return r;')
body('foreach_ref_reads_other_alias','references','Ref iteration reads updates made through the aggregate.',
     'int[] a=[n]; foreach(ref x;a) { a[0]=7; return x; } return 0;')
add('foreach_ref_return_writes','references','Ref writes survive a return from the body.',
    'int[] a; int f() { foreach(ref x;a) { x=8; return x; } return 0; } long entry(int n) { a=[n]; int z=f(); return a[0]*10+z; }')
body('foreach_reverse_ref_immediate','references','Reverse ref iteration also aliases storage immediately.',
     'int[] a=[1,n]; long r=0; foreach_reverse(ref x;a) { x=9; r=a[1]; break; } return r;')
body('foreach_index_ref_immediate','references','Index/ref-value iteration uses the same storage cell.',
     'int[] a=[n,2]; long s=0; foreach(i,ref x;a) { x+=3; s+=a[i]; } return s;')
body('foreach_ref_continue_break','references','Ref writes persist through continue and break.',
     'int[] a=[n,2,3]; foreach(i,ref x;a) { x+=4; if(i==0) continue; break; } return a[0]*100+a[1]*10+a[2];')
body('foreach_value_is_copy','iteration','Value-iteration locals cannot modify source elements.',
     'int[] a=[n,2]; foreach(int x;a) { x=99; } return a[0]*100+a[1];')

# Closures retain lexical cells, not caller state or a one-time snapshot.
add('delegate_copies_share_context','closures','Copies of a delegate share its captured environment.',
    'int delegate(int) make(int x) { return delegate(int d) { x+=d; return x; }; } long entry(int n) { auto f=make(n); auto g=f; int a=f(2); int b=g(3); return a*100+b; }')
add('two_closures_share_context','closures','Distinct closures created in one scope share captured variables.',
    'int delegate(int) f; int delegate(int) g; void setup(int n) { int x=n; f=delegate(int d) { x+=d; return x; }; g=(int d)=>x+d; } long entry(int n) { setup(n); int a=f(2); return a*100+g(3); }')
body('closure_sees_array_rebinding','closures','A closure captures the array variable, so later rebinding is visible.',
     'int[] a=[n,2]; auto f=(int i)=>a[i]; a=[7,8]; return f(0)*100+f(1);')
add('closure_captures_parameter_descriptor','closures','Captured by-value array parameter descriptor is independent of caller length.',
    'int delegate(int) make(int[] a) { return delegate(int x) { a.length=1; return a[0]+x; }; } long entry(int n) { int[] a=[n,2,3]; auto f=make(a); int x=f(2); return a.length*100+x; }')
body('closure_survives_block','closures','Captured variables survive their defining block.',
     'int delegate(int) f; { int x=n+5; f=(int y)=>x+y; } return f(2);')
body('recursive_delegate','closures','A delegate can read its own later-assigned lexical variable.',
     'int delegate(int) f; f=(int x)=>x<=0 ? 0 : x+f(x-1); return f(n);')
body('delegate_ref_variable','closures','Block delegates support ref parameters.',
     'auto f=delegate(ref int x) { x+=3; }; int a=n; f(a); return a;')
body('delegate_ref_array_element','closures','A delegate ref parameter can bind an indexed lvalue.',
     'auto f=delegate(ref int x) { x+=3; }; int[] a=[n]; f(a[0]); return a[0];')
add('string_returning_delegate','closures','Delegate return types can be strings.',
    'string delegate(int) make(string s) { return (int x)=>s[x..$]; } long entry(int n) { auto f=make("abcd"); string t=f(n%4); return t.length*100+cast(int)t[0]; }')
add('array_returning_delegate','closures','Delegate results can be aliased array views.',
    'int[] delegate(int) make(int[] a) { return (int x)=>a[x..$]; } long entry(int n) { int[] a=[n,2,3]; auto f=make(a); auto b=f(1); b[0]=9; return a[1]*100+b.length; }')
body('nested_function_updates_outer','closures','Nested named functions mutate lexical outer cells.',
     'int x=n; void f(int d) { x+=d; } f(2); f(3); return x;')
body('closure_short_circuit','closures','Calls in skipped logical operands must not mutate captures.',
     'int x=n; auto f=delegate(int d) { x+=d; return x; }; bool b=false && f(9)>0; return x+cast(int)b;')

# Cleanup covers each control-transfer form and interactions with references.
body('cleanup_reads_current_value','cleanup','Exit guards read current variable values.',
     'long r=0; { int x=n; scope(exit) r=x; x+=7; } return r;')
body('cleanup_lifo_dependencies','cleanup','Earlier guards see changes made by later guards.',
     'int x=n; long r=0; { scope(exit) r=x; scope(exit) x+=3; } return r;')
body('cleanup_conditional_registration','cleanup','Only reached guards register; nested conditional scope exits immediately.',
     'long r=0; { scope(exit) r=r*10+1; if(n%2==0) { scope(exit) r=r*10+2; } r=r*10+3; } return r;')
body('cleanup_while_continue','cleanup','while continue executes exited block guards.',
     'long r=0; int i=0; while(i<3) { scope(exit) r=r*10+i; i++; continue; } return r+n;')
body('cleanup_while_break','cleanup','while break runs guards once.',
     'long r=0; while(true) { scope(exit) r+=7; break; } return r+n;')
body('cleanup_do_break','cleanup','do/while break runs guards before leaving.',
     'long r=0; do { scope(exit) r+=7; break; } while(true); return r+n;')
body('cleanup_inner_continue_keeps_outer','cleanup','Inner continue must not unwind the still-active outer body.',
     'long r=0; for(int i=0;i<2;i++) { scope(exit) r=r*10+9; for(int j=0;j<2;j++) { scope(exit) r=r*10+j+1; continue; } } return r+n;')
body('cleanup_nested_block_break','cleanup','break unwinds all and only exited nested blocks.',
     'long r=0; for(int i=0;i<3;i++) { scope(exit) r=r*10+1; { scope(exit) r=r*10+2; break; } } return r+n;')
add('cleanup_void_early_return','cleanup','Void return unwinds guards.',
    'long r; void f(int n) { scope(exit) r+=7; if(n%2==0) return; r+=3; } long entry(int n) { f(n); return r; }')
add('cleanup_recursive_frames','cleanup','Recursive calls have independent cleanup activations.',
    'long r; int f(int x) { scope(exit) r+=x; if(x==0) return 0; return f(x-1)+1; } long entry(int n) { int z=f(n); return r*100+z; }')
add('cleanup_return_saved_scalar','cleanup','Return values are saved before guard mutations.',
    'int g; int f(int n) { g=n; scope(exit) g=99; return g; } long entry(int n) { int z=f(n); return z*100+g; }')
add('cleanup_return_saved_descriptor','interactions','Save a returned descriptor before local cleanup resizes it.',
    'int[] f(int[] a) { scope(exit) a.length=1; return a; } long entry(int n) { int[] a=[n,2,3]; auto b=f(a); return a.length*10+b.length; }')
add('cleanup_return_string_value','interactions','A string return value survives cleanup rebinding.',
    'string f() { string x="abc"; scope(exit) x="Z"; return x; } long entry(int n) { return cast(int)(f()=="abc")*100+n; }')
add('cleanup_return_delegate','interactions','Returned closures observe cleanup changes to captured cells.',
    'int delegate(int) make(int x) { scope(exit) x+=7; return (int y)=>x+y; } long entry(int n) { auto f=make(n); return f(2); }')
body('cleanup_foreach_ref_alias','interactions','Ref iteration writes are visible from cleanup in the same activation.',
     'int[] a=[n,2]; long r=0; foreach(i,ref x;a) { scope(exit) r+=a[i]; x+=3; } return r;')
add('cleanup_ref_parameter_return','interactions','Cleanup mutates an aliased ref argument after saving the scalar result.',
    'int f(ref int x) { scope(exit) x+=10; return x; } long entry(int n) { int[] a=[n]; int z=f(a[0]); return z*100+a[0]; }')
body('cleanup_empty_loop','cleanup','No loop-body guard registers when there is no iteration.',
     'long r=0; for(int i=0;i<0;i++) { scope(exit) r+=100; } foreach(v;0..0) { scope(exit) r+=10; } return r+n;')
body('cleanup_unreached_after_break','cleanup','A guard after an executed break is not reached.',
     'long r=0; while(true) { break; scope(exit) r+=100; } return r+n;')

# Required runtime and expression-syntax failures, with matching valid cases above.
body('negative_dynamic_index','errors','Negative indexing must not use Python indexing.',
     'int[] a=[1,2,3]; int i=-1-n; return a[i];',error=True)
body('empty_dynamic_index','errors','Any access to an empty array fails.',
     'int[] a; return a[n];',error=True)
body('static_upper_bound','errors','Static array indexing checks the exclusive upper bound.',
     'int[2] a=[1,2]; int i=n+2; return a[i];',error=True)
body('negative_string_index','errors','String indexing rejects negative positions.',
     'string a="abc"; int i=-1-n; return a[i];',error=True)
body('empty_string_index','errors','Empty string indexing fails.',
     'string a=""; return a[n];',error=True)
body('slice_negative_start','errors','Slice lower bounds cannot be negative.',
     'int[] a=[1,2,3]; int i=-1-n; auto b=a[i..2]; return b.length;',error=True)
body('slice_negative_end','errors','Slice upper bounds cannot be negative.',
     'int[] a=[1,2,3]; int i=-1-n; auto b=a[0..i]; return b.length;',error=True)
body('slice_both_beyond_end','errors','Even an empty slice beyond the end is invalid.',
     'int[] a=[1,2,3]; int i=n+4; auto b=a[i..i]; return b.length;',error=True)
body('nested_slice_out_of_view','errors','Bounds are checked against the view length, not its backing storage.',
     'int[] a=[1,2,3,4,5]; auto b=a[1..3]; return b[n+2];',error=True)
body('string_slice_clipping_forbidden','errors','String slicing must not silently clip the end.',
     'string a="abc"; auto b=a[0..n+4]; return b.length;',error=True)
body('assert_false_condition','errors','A false assertion raises instead of returning normally.',
     'assert(n==-1); return 0;',error=True)
body('assert_success_condition','errors','Successful assertions continue normally.',
     'assert(n>=0); return n+1;')
body('missing_rhs_assignment','syntax-errors','A missing expression operand is malformed syntax.',
     'int x=0; x=; return x;',inputs=[0],error=True)
body('missing_conditional_operand','syntax-errors','A missing ternary branch is malformed syntax.',
     'return n ? 1 : ;',inputs=[0],error=True)
body('unclosed_expression_parenthesis','syntax-errors','Unclosed expression parentheses are invalid.',
     'return (n+2;',inputs=[0],error=True)
body('unclosed_index_expression','syntax-errors','Unclosed indexing syntax is invalid.',
     'int[] a=[1,2]; return a[n;',inputs=[0],error=True)

# Deterministic interaction variants: offsets, mutation locations and control paths.
# These test multiple shapes, not only additional numeric inputs to one expression.
for offset in range(3):
    for width in (1,2,3):
        body(f'view_mutation_shape_{offset}_{width}','generated-interactions',
             'Nested views with different starting offsets and widths share exactly the selected elements.',
             f'int[] a=[1,2,3,4,5,6]; auto b=a[{offset}..{offset+width}]; auto c=b[]; c[{width-1}]=n+9; long s=0; foreach(v;a) {{ s=s*10+v; }} return s;')
for stop in (0,1,3):
    for skip in (0,2,4):
        body(f'cleanup_loop_paths_{stop}_{skip}','generated-interactions',
             'Cleanup, break and continue combinations have independent loop activations.',
             f'long r=0; for(int i=0;i<5;i++) {{ scope(exit) r=r*10+i+1; if(i=={skip}) continue; if(i=={stop}) break; }} return r+n;')
for depth in (1,2,3,4):
    expr='n'
    for i in range(depth):expr=f'(({expr}) * {i+2} - {i+1})'
    body(f'nested_arithmetic_depth_{depth}','generated-interactions',
         'Nested expression structure and unary/parenthesis parsing.',f'return {expr};',SIGNED)

assert len({c['name'] for c in CASES})==len(CASES)
