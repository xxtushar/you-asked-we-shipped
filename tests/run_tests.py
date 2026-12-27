"""Runs the three real workflows in a throwaway n8n, with Google faked. No real email or sheet is touched.

Setup:  npm install   and   pip install requests openpyxl
Run:    npm test
"""
import glob, json, os, re, shutil, subprocess, sys, time
from datetime import datetime, timedelta, timezone
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TMP = os.path.join(HERE, '.tmp')
FAKE, PORT = 9911, 5679
M, N = f'http://127.0.0.1:{FAKE}', f'http://127.0.0.1:{PORT}'
CLI = ['node', os.path.join(ROOT, 'node_modules', 'n8n', 'bin', 'n8n')]
if not os.path.exists(CLI[1]):
    sys.exit('n8n is not installed here yet. Run: npm install')

today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()   # the workflows use India time
day = lambda n: (today + timedelta(days=n)).isoformat()
serial = (today - datetime(1899, 12, 30).date()).days

env = {k: v for k, v in os.environ.items() if k.lower() not in ('http_proxy', 'https_proxy', 'all_proxy')}
env.update(
    N8N_USER_FOLDER=TMP, N8N_PORT=str(PORT), N8N_LISTEN_ADDRESS='127.0.0.1', N8N_RUNNERS_BROKER_PORT='5689',
    N8N_DIAGNOSTICS_ENABLED='false', N8N_VERSION_NOTIFICATIONS_ENABLED='false', N8N_TEMPLATES_ENABLED='false',
    N8N_SSRF_PROTECTION_ENABLED='false', FAKE_GOOGLE_PORT=str(FAKE), NO_PROXY='localhost,127.0.0.1',
    NODE_OPTIONS='--require "' + os.path.join(HERE, 'redirect_google.js').replace('\\', '/') + '"')


def cli(*args, **extra):
    r = subprocess.run(CLI + list(args), capture_output=True, text=True, encoding='utf-8', errors='replace', env={**env, **extra}, timeout=300)
    return r.stdout + r.stderr


def prepare():
    """Copies of the workflows with test settings and fake credentials. Nothing else is changed."""
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(os.path.join(TMP, 'wf'))
    values = {'sheetUrl': 'https://docs.google.com/spreadsheets/d/1TESTTESTTESTTESTTESTTESTTESTTESTTESTTESTTEST/edit?gid=0#gid=0',
              'productName': 'Demo <App>', 'yourEmail': 'pm@real.test', 'senderName': 'Tester', 'retestFormUrl': N + '/form/product-retest'}
    creds = {'n8n-nodes-base.googleSheets': ('googleSheetsOAuth2Api', 'cs'), 'n8n-nodes-base.gmail': ('gmailOAuth2', 'cg'),
             '@n8n/n8n-nodes-langchain.lmChatGoogleGemini': ('googlePalmApi', 'ca')}
    for i, f in enumerate(sorted(glob.glob(os.path.join(ROOT, 'workflows', '*.json'))), 1):
        d = json.load(open(f, encoding='utf-8'))
        d['id'] = f'wf{i}'
        for n in d['nodes']:
            if n['type'] in creds:
                k, v = creds[n['type']]
                n['credentials'] = {k: {'id': v, 'name': v}}
            if n['name'] == 'Config (edit me)':
                for a in n['parameters']['assignments']['assignments']:
                    a['value'] = values[a['name']]
        json.dump(d, open(os.path.join(TMP, 'wf', f'wf{i}.json'), 'w', encoding='utf-8'))
    token = {'clientId': 'a', 'clientSecret': 'b', 'oauthTokenData': {'access_token': 'x', 'refresh_token': 'y', 'token_type': 'Bearer', 'expires_in': 3599}}
    json.dump([{'id': 'cs', 'name': 'cs', 'type': 'googleSheetsOAuth2Api', 'data': token}, {'id': 'cg', 'name': 'cg', 'type': 'gmailOAuth2', 'data': token},
               {'id': 'ca', 'name': 'ca', 'type': 'googlePalmApi', 'data': {'host': M, 'apiKey': 'k'}}], open(os.path.join(TMP, 'creds.json'), 'w'))


st = lambda: requests.get(M + '/_state').json()
setm = lambda **k: requests.post(M + '/_set', json=k)
run = lambda i: cli('execute', f'--id=wf{i}', N8N_RUNNERS_BROKER_PORT='5699')


def form(path, vals):
    r = requests.post(f'{N}/form/{path}', files={k: (None, v) for k, v in vals.items()})
    return r.status_code


def fb(name, em, rate, txt, ok='Yes, tell me when it is fixed'):
    # field-0, field-1... follow the order of the questions in the "Feedback form" node
    form('product-feedback', {'field-0': name, 'field-1': em, 'field-2': rate, 'field-3': txt, 'field-4': ok})
    time.sleep(4)


def rows(tab):
    r = st()['tabs'][tab]
    return [dict(zip(r[0], x)) for x in r[1:]]


R = []


def ck(name, passed, detail=''):
    R.append(bool(passed))
    print('PASS' if passed else 'FAIL', name, '' if passed else detail, flush=True)


def checks():
    requests.get(M+'/_reset')
    fb('Riya','Riya@Real.test','2','login code took 5 min')
    s=st(); s['tabs']['Backlog'][1][0]='Login code arrives late'; s['tabs']['Feedback'][1][7]='Login code arrives late'; setm(tabs=s['tabs'])
    fb('Riya','riya@real.test','1','OTP again late'); fb('Om','om@real.test','2','otp slow <script>x</script>'); fb('No Mail','no@real.test','2','otp slow','No, thanks')
    fb('Zed','zed@real.test','5','great app'); fb('D','d@real.test','4','=HYPERLINK("x") want dark theme')
    f=rows('Feedback'); b=rows('Backlog')
    ck('6 rows saved',len(f)==6,f)
    ck('known problem reused with exact name',[r['theme'] for r in f[:4]]==['Login code arrives late']*4,[r['theme'] for r in f])
    ck('praise not in backlog; 2 problems',[r['theme'] for r in b]==['Login code arrives late','Dark mode is missing'],b)
    ck('no email/name sent to AI','real.test' not in json.dumps(st()['ai']) and 'Riya' not in json.dumps(st()['ai']))
    ck('timestamp clean','.' not in f[1]['submitted_at'],f[1]['submitted_at'])
    setm(aimode='junk'); fb('J','j@real.test','3','login junk'); setm(aimode='500'); fb('K','k@real.test','3','login down'); time.sleep(14); setm(aimode='ok')
    f=rows('Feedback'); ck('AI failures still saved',[ (r['theme'],r['ai_status']) for r in f[6:]]==[('Needs review','failed')]*2,f[6:]); ck('Needs review not in backlog',len(rows('Backlog'))==2)
    # brief
    o=run(2); m=st()['mails']; ck('brief sent',len(m)==1 and m[0]['to'].find('pm@real.test')>=0,o[-800:])
    h=m[0]['html']
    ck('3 unique users not 4 reports','3 users' in h,h); ck('no emails/names in brief','@real.test' not in h and 'Riya' not in h); ck('html escaped','<script>' not in h and 'Demo &lt;App&gt;' in h)
    ck('review flag','2 answers could not be sorted' in h); ck('no sample banner','includes sample data' not in h)
    # close loop
    def setrow(t,i,**k):
        s=st(); hd=s['tabs'][t][0]; r=s['tabs'][t][i]; r+=['']*(len(hd)-len(r))
        for a,v in k.items(): r[hd.index(a)]=v
        setm(tabs=s['tabs'])
    setm(mails=[]); setrow('Backlog',1,status='Shipped')
    run(3); ck('no date/note: nobody emailed',st()['mails']==[])
    run(2); ck('brief flags incomplete ship','users have not been told' in st()['mails'][0]['html']); setm(mails=[])
    setrow('Backlog',1,shipped_on=day(-1),what_shipped='Codes now arrive in 5 seconds & always'); run(3); ck('reported after ship date: not emailed',st()['mails']==[])
    run(2); ck('brief flags repeat after ship','after you shipped it' in st()['mails'][0]['html']); setm(mails=[])
    setrow('Backlog',1,shipped_on=day(10)); run(3); ck('future date waits',st()['mails']==[])
    setrow('Backlog',1,shipped_on=serial); setm(badmail='om@'); o=run(3); m=st()['mails']  # Sheets can return a date as a day number
    ck('day-number date works, one email for Riya, failed one skipped',[x['to'] for x in m]==['riya@real.test'],(m,o[-900:]))
    f=rows('Feedback'); ck('both Riya rows marked, Om not',[bool(r.get('followup_sent_at')) for r in f[:4]]==[True,True,False,False],f[:4])
    setm(badmail=''); run(3); m=st()['mails']; ck('Om retried once, no repeats, opt-out respected',sorted(x['to'] for x in m)==['om@real.test','riya@real.test'],[x['to'] for x in m]); run(3); ck('third run sends nothing',len(st()['mails'])==2)
    h=st()['mails'][0]['html']; link=re.search(r'href="([^"]+)"',h)[1]; ck('link has id',f[1]['feedback_id'] in link,link)
    pg=requests.get(link).text; ck('form page carries hidden id',f[1]['feedback_id'] in pg)
    form('product-retest',{'field-0':'5','field-1':'All good','field-2':f[1]['feedback_id']}); time.sleep(5)
    r=rows('Feedback')[1]; ck('new rating saved, old kept',r['retest_rating']==5 and r['rating']==1 and r['problem']=='OTP again late' and r['followup_sent_at']!='',r)
    b4=st()['tabs']; form('product-retest',{'field-0':'1','field-1':'x','field-2':'FB-fake'}); time.sleep(4); form('product-retest',{'field-0':'1','field-1':'x','field-2':''}); time.sleep(4); ck('fake or missing id changes nothing',st()['tabs']==b4)
    # sample
    requests.get(M+'/_reset'); s=st(); s['tabs']['Feedback']=s['tabs']['Feedback (sample)']; s['tabs']['Backlog']=s['tabs']['Backlog (sample)']; setm(tabs=s['tabs']); run(2); h=st()['mails'][0]['html']; ck('sample banner','includes sample data' in h); setm(mails=[])
    s=st(); [r.__setitem__(11,'') for r in s['tabs']['Feedback'][1:] if len(r)>11]; setm(tabs=s['tabs']); run(3); ck('sample people never emailed',st()['mails']==[])
    requests.get(M+'/_reset'); run(2); ck('empty sheet brief','No open problems' in st()['mails'][0]['html'])


def wait(url, seconds):
    for _ in range(seconds):
        try:
            if requests.get(url, timeout=2).ok:
                return
        except requests.RequestException:
            pass
        time.sleep(1)
    raise SystemExit(f'{url} did not start. See {os.path.join(TMP, "n8n.log")}')


if __name__ == '__main__':
    for url in (M + '/_state', N + '/healthz'):
        try:
            requests.get(url, timeout=2)
            sys.exit(f'Something is already running at {url}. Stop it first.')
        except requests.RequestException:
            pass
    prepare()
    started = []
    try:
        print('Starting a throwaway n8n. The first start can take a minute...', flush=True)
        log = open(os.path.join(TMP, 'n8n.log'), 'w')
        started.append(subprocess.Popen([sys.executable, os.path.join(HERE, 'fake_google.py')], env=env, stdout=log, stderr=log))
        wait(M + '/_state', 20)
        cli('import:credentials', '--input=' + os.path.join(TMP, 'creds.json'))
        out = cli('import:workflow', '--separate', '--input=' + os.path.join(TMP, 'wf'))
        if 'Successfully imported 3' not in out:
            sys.exit(out)
        for i in (1, 2, 3):
            cli('publish:workflow', f'--id=wf{i}')
        started.append(subprocess.Popen(CLI + ['start'], env=env, stdout=log, stderr=log))
        wait(N + '/healthz', 180)
        wait(N + '/form/product-feedback', 60)
        time.sleep(3)
        checks()
    finally:
        for p in reversed(started):
            p.terminate()
            try:
                p.wait(20)
            except subprocess.TimeoutExpired:
                p.kill()
    print(f'{sum(R)} of {len(R)} passed')
    sys.exit(0 if R and all(R) else 1)
