import requests,os,sys, json
TOKEN = open(os.path.join(os.path.dirname(__file__), '..', '.gh_token')).read().strip()
HEADERS = {'Authorization':f'token {TOKEN}','Accept':'application/vnd.github.v3+json'}
url = 'https://api.github.com/repos/xrig2026-afk/YearWallpaperBuilder/branches/main'
r = requests.get(url, headers=HEADERS)
print('status', r.status_code)
if r.status_code==200:
    j=r.json()
    print('branch:', j['name'])
    print('commit sha:', j['commit']['sha'])
    print('commit url:', j['commit']['url'])
    cj = requests.get(j['commit']['url'], headers=HEADERS).json()
    print('commit message:', cj.get('commit',{}).get('message'))
else:
    print(r.text)
