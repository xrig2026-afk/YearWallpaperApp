import os
import sys
import base64
import json
import pathlib
import requests

# Config
REPO = "xrig2026-afk/YearWallpaperBuilder"
BRANCH = "main"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
TOKEN_FILE = os.path.join(ROOT, '.gh_token')

SKIP_DIRS = {'build', 'dist', '.git', '__pycache__'}
SKIP_FILES = {'.gh_token'}

HEADERS = None
API = 'https://api.github.com'


def read_token():
    with open(TOKEN_FILE, 'r', encoding='utf-8') as f:
        return f.read().strip()


def files_to_upload():
    files = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        # skip directories
        rel = os.path.relpath(dirpath, ROOT)
        parts = rel.split(os.sep)
        if parts[0] in SKIP_DIRS:
            dirnames[:] = []
            continue
        # filter out skipped dirs
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn in SKIP_FILES:
                continue
            fp = os.path.join(dirpath, fn)
            relp = os.path.relpath(fp, ROOT).replace('\\', '/')
            files.append((fp, relp))
    return files


def ensure_repo(token):
    # check repo exists; if not, create it under the authenticated user
    owner, name = REPO.split('/')
    url = f"{API}/repos/{owner}/{name}"
    r = requests.get(url, headers=HEADERS)
    if r.status_code == 200:
        return True
    # try creating (only works if authenticated user == owner)
    url2 = f"{API}/user/repos"
    payload = {"name": name, "private": False}
    r2 = requests.post(url2, headers=HEADERS, json=payload)
    return r2.status_code in (201, 202)


def upload_file(fp, path):
    with open(fp, 'rb') as f:
        data = f.read()
    content_b64 = base64.b64encode(data).decode('utf-8')
    url = f"{API}/repos/{REPO}/contents/{path}"
    # check if file exists to include sha
    r = requests.get(url, headers=HEADERS)
    payload = {"message": f"Add {path}", "content": content_b64, "branch": BRANCH}
    if r.status_code == 200:
        existing = r.json()
        payload['sha'] = existing.get('sha')
    put = requests.put(url, headers=HEADERS, json=payload)
    if put.status_code not in (200, 201):
        print(f"Failed {path}: {put.status_code} {put.text}")
        return False
    return True


def main():
    global HEADERS
    token = read_token()
    HEADERS = {"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}

    ok = ensure_repo(token)
    if not ok:
        print("Repository not accessible or cannot be created. Check token/permissions.")
        return 1

    # create README and .gitignore
    readme = os.path.join(ROOT, 'README.md')
    if not os.path.exists(readme):
        with open(readme, 'w', encoding='utf-8') as f:
            f.write('# YearWallpaperBuilder\n\nGenerated from local workspace.')
    gitignore = os.path.join(ROOT, '.gitignore')
    if not os.path.exists(gitignore):
        with open(gitignore, 'w', encoding='utf-8') as f:
            f.write('build/\ndist/\n__pycache__/\n*.pyc\n')

    files = files_to_upload()
    # add README and .gitignore first
    ordered = []
    for pref in ('README.md', '.gitignore'):
        p = os.path.join(ROOT, pref)
        if os.path.exists(p):
            ordered.append((p, pref))
    for it in files:
        if it[1] in ('README.md', '.gitignore'):
            continue
        ordered.append(it)

    errors = 0
    for fp, rel in ordered:
        print('Uploading', rel)
        if not upload_file(fp, rel):
            errors += 1
    if errors:
        print(f'Completed with {errors} errors')
        return 2
    print('All files uploaded successfully to', REPO)
    return 0

if __name__ == '__main__':
    sys.exit(main())
