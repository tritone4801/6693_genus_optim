"""Read this project's GitHub metadata through its existing Git credential helper.

Credentials remain in process memory, are sent only to GitHub, and are never
logged or written. The request is a read-only GET for the configured repository.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.request
root=Path(__file__).resolve().parents[1]
repo=root.parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,default=Path('control/development/project_remote_metadata.json'),
                    help='New metadata file; relative paths are resolved under R9')
args=parser.parse_args()
output=args.output if args.output.is_absolute() else root/args.output
if output.exists():
    raise SystemExit('Metadata output already exists; use --output with a new filename')
if not output.parent.is_dir():
    raise SystemExit('Metadata output parent must already exist')
expected='https://github.com/tritone4801/6693_genus_optim.git'
url=subprocess.check_output(['git','remote','get-url','origin'],cwd=repo,text=True).strip()
if url!=expected:raise ValueError('Unexpected project remote')
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
result=subprocess.run(['git','credential','fill'],cwd=repo,env=env,
    input='protocol=https\nhost=github.com\npath=tritone4801/6693_genus_optim.git\n\n',
    capture_output=True,text=True,timeout=20)
if result.returncode:raise SystemExit('Existing noninteractive Git credentials unavailable')
credential=dict(line.split('=',1) for line in result.stdout.splitlines() if '=' in line)
if not credential.get('password'):raise SystemExit('Existing Git credential helper did not return an access token')
request=urllib.request.Request('https://api.github.com/repos/tritone4801/6693_genus_optim',
    headers={'Authorization':'Bearer '+credential['password'],
             'Accept':'application/vnd.github+json','User-Agent':'R9-project-metadata-read'})
try:
    with urllib.request.urlopen(request,timeout=20) as response:data=json.load(response)
except urllib.error.HTTPError as error:
    raise SystemExit('GitHub metadata HTTP '+str(error.code)) from None
finally:
    credential.clear()
record={key:data.get(key) for key in ('full_name','html_url','private','visibility','default_branch','permissions')}
record.update(observed_at=time.time(),method='existing Git helper; fixed repository read-only API')
if record['full_name']!='tritone4801/6693_genus_optim':raise ValueError('GitHub returned a different repository')
with output.open('x') as stream:json.dump(record,stream,indent=2);stream.write('\n')
print(json.dumps(record))
