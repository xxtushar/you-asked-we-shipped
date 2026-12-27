# Test only: a small in-memory stand-in for Google Sheets, Gmail and Gemini.
import json,re,base64,os,email,glob
from http.server import *
from urllib.parse import urlparse,parse_qs,unquote
from openpyxl import load_workbook
from datetime import datetime
X=glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sheet','*.xlsx'))[0]
def tabs():
    wb=load_workbook(X); d={}
    for ws in wb:
        rows=[[ (c.strftime('%Y-%m-%d') if isinstance(c,datetime) else ('' if c is None else c)) for c in r] for r in ws.iter_rows(values_only=True)]
        while rows and all(c=='' for c in rows[-1]): rows.pop()
        for r in rows:
            while r and r[-1]=='': r.pop()
        d[ws.title]=rows
    return d
S={'tabs':tabs(),'mails':[],'ai':[],'aimode':'ok','badmail':'','calls':[]}
def col(c):
    n=0
    for ch in c:n=n*26+ord(ch)-64
    return n-1
def rng(r):
    r=unquote(r); t,_,a=r.partition('!'); return t.strip("'"),a
def setcell(t,r,c,v):
    rows=S['tabs'][t]
    while len(rows)<=r: rows.append([])
    while len(rows[r])<=c: rows[r].append('')
    rows[r][c]=v
def write(t,a,vals):
    m=re.match(r'([A-Z]*)(\d+)',a); c0=col(m[1]) if m[1] else 0; r0=int(m[2])-1
    for i,row in enumerate(vals):
        for j,v in enumerate(row):
            if v is not None: setcell(t,r0+i,c0+j,v)
class H(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,o,code=200):
        b=json.dumps(o).encode(); s.send_response(code); s.send_header('content-type','application/json'); s.send_header('content-length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def body(s):
        if 'chunked' in s.headers.get('transfer-encoding',''):
            b=b''
            while True:
                n=int(s.rfile.readline(),16)
                b+=s.rfile.read(n); s.rfile.readline()
                if n==0: break
        else: b=s.rfile.read(int(s.headers.get('content-length',0)))
        try:return json.loads(b)
        except Exception:return {'raw':b.decode(errors='replace')}
    def do_PUT(s):s.do('PUT')
    def do_GET(s):s.do('GET')
    def do_POST(s):s.do('POST')
    def do(s,meth):
        u=urlparse(s.path); p=u.path; b=s.body() if meth!='GET' else None; S['calls'].append(meth+' '+s.path[:150])
        if p=='/_state': return s.out(S)
        if p=='/_set': S.update(b); return s.out({})
        if p=='/_reset': S.update(tabs=tabs(),mails=[],ai=[],aimode='ok',badmail='',calls=[]); return s.out({})
        if ':generateContent' in p or ':streamGenerateContent' in p:
            S['ai'].append({'path':p,'body':b}); txt=json.dumps(b)
            if S['aimode']=='500': return s.out({'error':{'code':400,'message':'mock failure'}},400)
            fbk=b['contents'][-1]['parts'][0]['text'].split('Feedback:\n"""')[1].lower()
            if S['aimode']=='junk': t='Sure! I think this is about login.'
            elif 'login' in fbk or 'otp' in fbk: t='```json\n{"theme":"login code arrives LATE","severity":3,"summary":"Login code is slow."}\n```'
            elif 'great' in fbk: t='{"theme":"No problem reported","severity":1,"summary":"Praise."}'
            else: t='{"theme":"Dark mode is missing","severity":1,"summary":"Wants dark mode."}'
            r={'candidates':[{'content':{'role':'model','parts':[{'text':t}]},'finishReason':'STOP','index':0}],'usageMetadata':{'promptTokenCount':1,'candidatesTokenCount':1,'totalTokenCount':2}}
            if 'stream' in p:
                d=('data: '+json.dumps(r)+'\n\n').encode(); s.send_response(200); s.send_header('content-type','text/event-stream'); s.send_header('content-length',str(len(d))); s.end_headers(); s.wfile.write(d); return
            return s.out(r)
        if '/gmail/' in p:
            raw=b.get('raw',''); m=email.message_from_bytes(base64.urlsafe_b64decode(raw+'==='))
            from email.header import decode_header,make_header
            if S['badmail'] and S['badmail'] in m['to']: return s.out({'error':{'code':400,'message':'mock mail failure'}},400)
            html=[x.get_payload(decode=True).decode() for x in m.walk() if x.get_content_type()=='text/html']
            S['mails'].append({'to':m['to'],'subject':str(make_header(decode_header(m['subject']))),'html':html[0] if html else ''}); return s.out({'id':'m%d'%len(S['mails'])})
        m=re.match(r'/v4/spreadsheets/([^/:]+)(.*)',p)
        if not m: return s.out({'error':{'code':404,'message':p}},404)
        if m[1]!='1TESTTESTTESTTESTTESTTESTTESTTESTTESTTESTTEST': return s.out({'error':{'code':404,'message':'not found '+m[1]}},404)
        rest=m[2]
        if rest=='' and meth=='GET': return s.out({'sheets':[{'properties':{'sheetId':i,'title':t,'gridProperties':{'rowCount':1000,'columnCount':26}}} for i,t in enumerate(S['tabs'])]})
        if rest==':batchUpdate': return s.out({})
        if rest=='/values:batchUpdate':
            for d in b['data']: t,a=rng(d['range']); write(t,a,d['values'])
            return s.out({})
        if rest.endswith(':append'):
            t,a=rng(rest[8:-7]); assert t in S['tabs'],t
            S['tabs'][t]+= [[('' if v is None else v) for v in r] for r in b['values']]; return s.out({})
        t,a=rng(rest[8:]); rows=S['tabs'].get(t)
        if rows is None: return s.out({'error':{'code':400,'message':'Unable to parse range '+t}},400)
        if meth=='PUT': write(t,a,b['values']); return s.out({})
        mm=re.match(r'^(\d+):(\d+)$',a); mc=re.match(r'^([A-Z]+)(\d*):([A-Z]+)(\d*)$',a)
        if mm: v=rows[int(mm[1])-1:int(mm[2])]
        elif mc:
            r0=int(mc[2] or 1)-1; r1=int(mc[4]) if mc[4] else None; v=[r[col(mc[1]):col(mc[3])+1] for r in rows[r0:r1]]
        else: v=rows
        return s.out({'range':unquote(rest[8:]),'majorDimension':'ROWS',**({'values':v} if v else {})})
ThreadingHTTPServer(('127.0.0.1',int(os.environ['FAKE_GOOGLE_PORT'])),H).serve_forever()
