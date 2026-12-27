// Test only: sends every googleapis.com request to the local fake in fake_google.py
const https=require('https'),http=require('http');
const orig=https.request;
https.request=function(...a){ let o=a.find(x=>x&&typeof x==='object'&&!(x instanceof URL)&&typeof x!=='function')||{}; const u=a[0] instanceof URL?a[0]:(typeof a[0]==='string'?new URL(a[0]):null);
 const h=(o.hostname||o.host||(u&&u.hostname)||'').split(':')[0];
 if(/googleapis\.com$/.test(h)){ const cb=a.find(x=>typeof x==='function'); const n={method:o.method||'GET',path:o.path||(u.pathname+u.search),headers:{...(o.headers||{}),'x-real-host':h},hostname:'127.0.0.1',port:Number(process.env.FAKE_GOOGLE_PORT)}; return http.request(n,cb);} return orig.apply(this,a);};
