import json, sys, urllib.request, http.cookiejar
BASE='http://localhost:8099'; DB='19_gantt_neo_ee_manual'
class RPC:
    def __init__(self, login, pw=None):
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.post('/web/session/authenticate', {'db': DB, 'login': login, 'password': pw or login})
    def post(self, url, params):
        req = urllib.request.Request(BASE+url, json.dumps({'jsonrpc':'2.0','method':'call','params':params}).encode(), {'Content-Type':'application/json'})
        r = json.load(self.op.open(req))
        if 'error' in r: raise RuntimeError(r['error']['data'].get('message') or r['error'])
        return r['result']
    def call(self, model, method, args=(), **kw):
        return self.post('/web/dataset/call_kw', {'model':model,'method':method,'args':list(args),'kwargs':kw})
