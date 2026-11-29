"""Independent, small reference interpreter for the task's documented D subset.

Expected test answers are separately generated with the official LDC compiler.
This implementation is never part of the agent's starting environment.
"""
import ast
import re


class DError(Exception): pass
class Return(Exception):
    def __init__(self, value): self.value = value
class Break(Exception): pass
class Continue(Exception): pass


TOKEN = re.compile(r'''\s+|//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|0[xX][0-9a-fA-F_]+[uUlL]*|\d[\d_]*[uUlL]*|[A-Za-z_][A-Za-z_0-9]*|>>>=|>>>|<<=|>>=|==|!=|<=|>=|&&|\|\||\+\+|--|\+=|-=|\*=|/=|%=|~=|&=|\|=|\^=|<<|>>|\.\.|=>|.''', re.S)

def tokens(source):
    out=[]; pos=0
    while pos<len(source):
        if source.startswith('/+',pos):
            depth=1;pos+=2
            while depth and pos<len(source):
                if source.startswith('/+',pos):depth+=1;pos+=2
                elif source.startswith('+/',pos):depth-=1;pos+=2
                else:pos+=1
            if depth:raise DError('Unterminated nested comment')
            continue
        m=TOKEN.match(source,pos)
        if not m:raise DError('Invalid token')
        t=m.group();pos=m.end()
        if t.isspace() or t.startswith('//') or t.startswith('/*'):continue
        out.append(t)
    return out+['<EOF>']

BASE={'int','long','bool','char','string','void','auto','size_t'}
PREC={'=':1,'+=':1,'-=':1,'*=':1,'/=':1,'%=':1,'~=':1,'&=':1,'|=':1,'^=':1,
      '||':3,'&&':4,'|':5,'^':6,'&':7,'==':8,'!=':8,'<':9,'>':9,'<=':9,'>=':9,
      '<<':10,'>>':10,'+':11,'-':11,'~':11,'*':12,'/':12,'%':12}

class Parser:
    def __init__(self,source):self.ts=tokens(source);self.i=0
    def peek(self,n=0):return self.ts[min(self.i+n,len(self.ts)-1)]
    def pop(self):t=self.peek();self.i+=1;return t
    def match(self,t):
        if self.peek()==t:self.i+=1;return True
        return False
    def need(self,t):
        if not self.match(t):raise DError('Expected '+t+', found '+self.peek())
    def ident(self):
        t=self.pop()
        if not re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',t):raise DError('Expected identifier: '+t)
        return t
    def typ(self):
        kind=self.pop()
        if kind not in BASE:raise DError('Unknown type '+kind)
        result=(kind,)
        while True:
            if self.match('['):
                if self.match(']'):result=('array',result,None)
                else:
                    n=int(self.pop());self.need(']');result=('array',result,n)
            elif self.match('delegate'):
                self.need('(');ps=[]
                if self.peek()!=')':
                    while True:
                        ps.append(self.typ())
                        if not self.match(','):break
                self.need(')');result=('delegate',result,ps)
            else:break
        return result
    def params(self):
        self.need('(');ps=[]
        if self.peek()!=')':
            while True:
                ref=self.match('ref');typ=self.typ();name=self.ident();ps.append((name,typ,ref))
                if not self.match(','):break
        self.need(')');return ps
    def declaration(self,semi=True):
        typ=self.typ();name=self.ident()
        if self.peek()=='(':
            ps=self.params();body=self.statement();return ('function',name,typ,ps,body)
        init=self.expr() if self.match('=') else None
        if semi:self.need(';')
        return ('decl',name,typ,init)
    def statement(self):
        if self.match('{'):
            ss=[]
            while not self.match('}'):
                if self.peek()=='<EOF>':raise DError('Unterminated block')
                ss.append(self.statement())
            return ('block',ss)
        if self.match(';'):return ('empty',)
        if self.match('if'):
            self.need('(');e=self.expr();self.need(')');a=self.statement()
            b=self.statement() if self.match('else') else ('empty',)
            return ('if',e,a,b)
        if self.match('while'):
            self.need('(');e=self.expr();self.need(')');return ('while',e,self.statement())
        if self.match('do'):
            body=self.statement();self.need('while');self.need('(');e=self.expr();self.need(')');self.need(';')
            return ('do',e,body)
        if self.match('for'):
            self.need('(')
            if self.match(';'):init=('empty',)
            elif self.peek() in BASE:init=self.declaration()
            else:init=('expr',self.expr());self.need(';')
            cond=('lit',True) if self.peek()==';' else self.expr();self.need(';')
            step=None if self.peek()==')' else self.expr();self.need(')')
            return ('for',init,cond,step,self.statement())
        if self.peek() in ('foreach','foreach_reverse'):
            reverse=self.pop()=='foreach_reverse';self.need('(');ps=[]
            while True:
                ref=self.match('ref');typ=self.typ() if self.peek() in BASE else ('auto',)
                ps.append((self.ident(),typ,ref))
                if not self.match(','):break
            self.need(';');seq=self.expr()
            if self.match('..'):seq=('range',seq,self.expr())
            self.need(')');return ('foreach',ps,seq,self.statement(),reverse)
        if self.match('scope'):
            self.need('(');self.need('exit');self.need(')');return ('scope',self.statement())
        if self.match('return'):
            e=None if self.peek()==';' else self.expr();self.need(';');return ('return',e)
        if self.peek() in ('break','continue'):
            t=self.pop();self.need(';');return (t,)
        if self.peek() in BASE:return self.declaration()
        e=self.expr();self.need(';');return ('expr',e)
    def expr(self,minprec=0):
        t=self.pop()
        if t in ('+','-','!','~','++','--'):node=('unary',t,self.expr(13))
        elif t=='cast':
            self.need('(');typ=self.typ();self.need(')');node=('cast',typ,self.expr(13))
        elif t=='(':
            old=self.i-1
            try:
                self.i=old;ps=self.params()
                if self.match('=>'):node=('lambda',ps,('return',self.expr(1)))
                elif self.peek()=='{':node=('lambda',ps,self.statement())
                else:raise DError('not lambda')
            except (DError,ValueError):
                self.i=old+1;node=self.expr();self.need(')')
        elif t=='delegate':
            ps=self.params() if self.peek()=='(' else []
            node=('lambda',ps,self.statement())
        elif t=='[':
            es=[]
            if self.peek()!=']':
                while True:
                    es.append(self.expr())
                    if not self.match(','):break
                    if self.peek()==']':break
            self.need(']');node=('array',es)
        elif t.startswith('"'):node=('string',ast.literal_eval(t))
        elif t.startswith("'"):node=('lit',ord(ast.literal_eval(t)))
        elif t[0].isdigit():
            clean=re.sub('[uUlL]+$','',t).replace('_','');node=('lit',int(clean,16 if clean.lower().startswith('0x') else 10))
        elif t in ('true','false','null'):node=('lit',{'true':True,'false':False,'null':None}[t])
        elif re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*|\$',t):node=('name',t)
        else:raise DError('Unexpected expression token '+t)
        while True:
            t=self.peek()
            if t=='(':
                self.pop();args=[]
                if self.peek()!=')':
                    while True:
                        args.append(self.expr())
                        if not self.match(','):break
                self.need(')');node=('call',node,args)
            elif t=='[':
                self.pop()
                if self.match(']'):node=('slice',node,None,None)
                else:
                    first=self.expr()
                    if self.match('..'):
                        last=self.expr();self.need(']');node=('slice',node,first,last)
                    else:self.need(']');node=('index',node,first)
            elif t=='.':self.pop();node=('attr',node,self.ident())
            elif t in ('++','--'):self.pop();node=('post',t,node)
            elif t=='?' and minprec<=2:
                self.pop();yes=self.expr();self.need(':');node=('ternary',node,yes,self.expr(2))
            elif t in PREC and PREC[t]>=minprec:
                self.pop();p=PREC[t];rhs=self.expr(p if p==1 else p+1);node=('binary',t,node,rhs)
            else:break
        return node
    def program(self):
        ss=[]
        while self.peek()!='<EOF>':
            if self.match('module'):
                self.ident();self.need(';');continue
            ss.append(self.declaration())
        return ss


class Array:
    def __init__(self,data=None,start=0,length=None,static=False,immutable=False,text=False):
        self.data=[] if data is None else data;self.start=start
        self.length=len(self.data)-start if length is None else length
        self.static=static;self.immutable=immutable;self.text=text
    def vals(self):return self.data[self.start:self.start+self.length]
    def copy(self):
        if self.static:return Array([copy(v) for v in self.vals()],static=True,immutable=self.immutable,text=self.text)
        return Array(self.data,self.start,self.length,immutable=self.immutable,text=self.text)
    def idx(self,i):
        if not isinstance(i,int) or not 0<=i<self.length:raise DError('Array bounds')
        return self.data[self.start+i]
    def put(self,i,v):
        self.idx(i)
        if self.immutable:raise DError('Immutable array')
        self.data[self.start+i]=copy(v)
    def slice(self,lo,hi):
        if not 0<=lo<=hi<=self.length:raise DError('Slice bounds')
        return Array(self.data,self.start+lo,hi-lo,immutable=self.immutable,text=self.text)

def copy(v):return v.copy() if isinstance(v,Array) else v
def convert(v,typ):
    k=typ[0]
    if k=='auto':return copy(v)
    if k=='array':
        if v is None:v=Array([default(typ[1]) for _ in range(typ[2] or 0)])
        if not isinstance(v,Array):raise DError('Expected array')
        if typ[2] is not None:
            if v.length!=typ[2]:raise DError('Static array length')
            return Array([convert(x,typ[1]) for x in v.vals()],static=True)
        w=v.copy();w.static=False;return w
    if k=='string':
        if v is None:return Array(immutable=True,text=True)
        w=v.copy();w.static=False;w.immutable=True;w.text=True;return w
    if k in ('delegate','void'):return v
    if k=='bool':return truth(v)
    if k=='char':return int(v or 0)%256
    if k=='int':return (int(v or 0)+(1<<31))%(1<<32)-(1<<31)
    if k in ('long','size_t'):return int(v or 0)
    raise DError('Unknown conversion '+k)
def default(typ):
    if typ[0]=='array':return convert(None,typ)
    if typ[0]=='string':return convert(None,typ)
    return None if typ[0] in ('delegate','void') else False if typ[0]=='bool' else 0
def truth(v):return v.length!=0 if isinstance(v,Array) else bool(v)
def eq(a,b):
    if isinstance(a,Array) and isinstance(b,Array):return len(a.vals())==len(b.vals()) and all(eq(x,y) for x,y in zip(a.vals(),b.vals()))
    if a is None and isinstance(b,Array):return b.length==0
    if b is None and isinstance(a,Array):return a.length==0
    return a==b

class Cell:
    def __init__(self,value,typ=('auto',)):self.typ=typ;self.value=convert(value,typ)
    def get(self):return self.value
    def set(self,v):
        converted=convert(v,self.typ)
        if isinstance(self.value,Array) and self.value.static:
            if not isinstance(converted,Array) or converted.length!=self.value.length:
                raise DError('Static array assignment length')
            # Assignment updates the existing static object, including extant views.
            for i,x in enumerate(converted.vals()):self.value.put(i,x)
        else:self.value=converted
        return self.value
class IndexCell:
    def __init__(self,arr,index):self.arr=arr;self.index=index
    def get(self):return self.arr.idx(self.index)
    def set(self,v):self.arr.put(self.index,v);return v
class Env:
    def __init__(self,parent=None):self.parent=parent;self.cells={}
    def find(self,name):
        if name in self.cells:return self.cells[name]
        if self.parent:return self.parent.find(name)
        raise DError('Unknown name '+name)
    def add(self,name,value,typ=('auto',)):self.cells[name]=Cell(value,typ)
class Function:
    def __init__(self,params,body,env,typ=('auto',)):self.params=params;self.body=body;self.env=env;self.typ=typ


class Runtime:
    def __init__(self,source):
        self.globalenv=Env();nodes=Parser(source).program()
        for s in nodes:
            if s[0]=='function':self.stmt(s,self.globalenv,[])
        for s in nodes:
            if s[0]!='function':self.stmt(s,self.globalenv,[])
    def lvalue(self,node,env):
        if node[0]=='name':return env.find(node[1])
        if node[0]=='index':
            a=self.eval(node[1],env);e=Env(env);e.add('$',a.length)
            return IndexCell(a,self.eval(node[2],e))
        raise DError('Not assignable')
    def assign(self,node,value,env):
        if node[0]=='slice':
            a=self.eval(node,env)
            if isinstance(value,Array):
                if value.length!=a.length:raise DError('Slice assignment lengths differ')
                values=value.vals()
            else:values=[value]*a.length
            for i,v in enumerate(values):a.put(i,v)
            return a
        if node[0]=='attr' and node[2]=='length':
            cell=self.lvalue(node[1],env);a=cell.get()
            if a.static or a.immutable or value<0:raise DError('Invalid length assignment')
            if value<=a.length:
                cell.set(a.slice(0,value));return value
            vals=a.vals()[:value]
            vals.extend([0]*(value-len(vals)))
            cell.set(Array(vals));return value
        return self.lvalue(node,env).set(value)
    def invoke(self,f,args,caller=None,exprargs=None):
        if not isinstance(f,Function):raise DError('Not callable')
        if len(args)!=len(f.params):raise DError('Argument count')
        e=Env(f.env)
        for i,(name,typ,ref) in enumerate(f.params):
            if ref:
                if caller is None:raise DError('Reference argument unavailable')
                e.cells[name]=args[i]
            else:e.add(name,args[i],typ)
        try:self.stmt(f.body,e,[])
        except Return as r:return convert(r.value,f.typ)
        return None
    def eval(self,node,env):
        k=node[0]
        if k=='lit':return node[1]
        if k=='string':return Array(list(node[1].encode('utf-8')),immutable=True,text=True)
        if k=='name':return env.find(node[1]).get()
        if k=='array':return Array([copy(self.eval(x,env)) for x in node[1]])
        if k=='lambda':return Function(node[1],node[2],env)
        if k=='cast':return convert(self.eval(node[2],env),node[1])
        if k=='index':return self.lvalue(node,env).get()
        if k=='slice':
            a=self.eval(node[1],env);e=Env(env);e.add('$',a.length)
            lo=0 if node[2] is None else self.eval(node[2],e)
            hi=a.length if node[3] is None else self.eval(node[3],e)
            return a.slice(lo,hi)
        if k=='attr':
            a=self.eval(node[1],env);prop=node[2]
            if prop=='length':return a.length
            if prop in ('dup','idup'):return Array([copy(x) for x in a.vals()],immutable=prop=='idup',text=a.text)
            raise DError('Unknown property '+prop)
        if k=='call':
            if node[1]==('name','assert'):
                if not truth(self.eval(node[2][0],env)):raise DError('Assertion failed')
                return None
            f=self.eval(node[1],env)
            if not isinstance(f,Function) or len(f.params)!=len(node[2]):raise DError('Invalid call')
            args=[self.lvalue(x,env) if p[2] else self.eval(x,env) for x,p in zip(node[2],f.params)]
            return self.invoke(f,args,env,node[2])
        if k=='post':
            cell=self.lvalue(node[2],env);old=copy(cell.get());cell.set(old+(1 if node[1]=='++' else -1));return old
        if k=='unary':
            op=node[1]
            if op in ('++','--'):
                cell=self.lvalue(node[2],env);return cell.set(cell.get()+(1 if op=='++' else -1))
            v=self.eval(node[2],env)
            if op=='!':return not truth(v)
            if op=='-':return -v
            if op=='+':return +v
            if op=='~':return ~v
        if k=='ternary':return self.eval(node[2] if truth(self.eval(node[1],env)) else node[3],env)
        if k=='range':return list(range(self.eval(node[1],env),self.eval(node[2],env)))
        if k=='binary':
            op=node[1]
            if op=='=':return self.assign(node[2],self.eval(node[3],env),env)
            if op in ('+=','-=','*=','/=','%=','~=','&=','|=','^='):
                target=self.lvalue(node[2],env)
                left=copy(target.get());right=self.eval(node[3],env)
                return target.set(self.binop(op[:-1],left,right))
            left=self.eval(node[2],env)
            if op=='&&':return truth(left) and truth(self.eval(node[3],env))
            if op=='||':return truth(left) or truth(self.eval(node[3],env))
            return self.binop(op,left,self.eval(node[3],env))
        raise DError('Unknown expression '+str(node))
    def binop(self,op,a,b):
        if op=='~':
            aa=a.vals() if isinstance(a,Array) else [a]
            bb=b.vals() if isinstance(b,Array) else [b]
            return Array([copy(v) for v in aa+bb],text=isinstance(a,Array) and a.text,immutable=isinstance(a,Array) and a.immutable)
        if op=='==':return eq(a,b)
        if op=='!=':return not eq(a,b)
        if op=='+':return a+b
        if op=='-':return a-b
        if op=='*':return a*b
        if op in ('/','%'):
            if b==0:raise DError('Division by zero')
            q=(abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1)
            return q if op=='/' else a-q*b
        if op=='<':return a<b
        if op=='>':return a>b
        if op=='<=':return a<=b
        if op=='>=':return a>=b
        if op=='&':return a&b
        if op=='|':return a|b
        if op=='^':return a^b
        if op=='<<':return a<<b
        if op=='>>':return a>>b
        raise DError('Unknown operator '+op)
    def block(self,ss,env):
        e=Env(env);cleanups=[]
        try:
            for s in ss:self.stmt(s,e,cleanups)
        finally:
            for stmt,captured in reversed(cleanups):self.stmt(stmt,captured,[])
    def scoped(self,node,env):
        if node[0]=='block':self.stmt(node,env,[])
        else:self.block([node],env)
    def stmt(self,node,env,cleanups):
        k=node[0]
        if k=='empty':return
        if k=='block':self.block(node[1],env)
        elif k=='decl':env.add(node[1],default(node[2]) if node[3] is None else self.eval(node[3],env),node[2])
        elif k=='function':env.add(node[1],Function(node[3],node[4],env,node[2]))
        elif k=='expr':self.eval(node[1],env)
        elif k=='scope':
            # Freeze visible bindings (cells remain live), so a later shadowing
            # declaration cannot change which variable the cleanup refers to.
            captured=Env(env.parent);captured.cells=env.cells.copy();cleanups.append((node[1],captured))
        elif k=='return':raise Return(copy(self.eval(node[1],env)) if node[1] is not None else None)
        elif k=='break':raise Break()
        elif k=='continue':raise Continue()
        elif k=='if':self.scoped(node[2] if truth(self.eval(node[1],env)) else node[3],env)
        elif k in ('while','do'):
            first=True
            while (k=='do' and first) or truth(self.eval(node[1],env)):
                first=False
                try:self.scoped(node[2],env)
                except Continue:pass
                except Break:break
        elif k=='for':
            e=Env(env);self.stmt(node[1],e,[])
            while truth(self.eval(node[2],e)):
                try:self.scoped(node[4],e)
                except Continue:pass
                except Break:break
                if node[3] is not None:self.eval(node[3],e)
        elif k=='foreach':
            seq=self.eval(node[2],env)
            indices=list(range(seq.length if isinstance(seq,Array) else len(seq)))
            if node[4]:indices.reverse()
            for i in indices:
                e=Env(env)
                for j,(name,typ,ref) in enumerate(node[1]):
                    isindex=len(node[1])==2 and j==0
                    if isindex:e.add(name,i,typ)
                    elif ref:
                        if not isinstance(seq,Array):raise DError('Reference iteration requires array')
                        e.cells[name]=IndexCell(seq,i)
                    else:e.add(name,seq.idx(i) if isinstance(seq,Array) else seq[i],typ)
                try:self.scoped(node[3],e)
                except Continue:pass
                except Break:break
        else:raise DError('Unknown statement '+k)
    def entry(self,n):return self.invoke(self.globalenv.find('entry').get(),[n])


def evaluate(source, value):
    return int(Runtime(source).entry(value))


if __name__=='__main__':
    import sys
    from pathlib import Path
    try:
        print(evaluate(Path(sys.argv[1]).read_text(),int(sys.argv[2])))
    except Exception as error:
        print(type(error).__name__+': '+str(error),file=sys.stderr)
        raise SystemExit(1)
