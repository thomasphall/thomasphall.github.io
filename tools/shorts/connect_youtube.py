"""Run locally with a Desktop OAuth client and authenticated GitHub CLI."""
import subprocess
import sys
from google_auth_oauthlib.flow import InstalledAppFlow
from youtube_publish import channel, HANDLE

REPO = 'thomasphall/thomasphall.github.io'


def gh(*args, value=None):
    subprocess.run(['gh',*args,'--repo',REPO],input=value,text=True,check=True)


if __name__ == '__main__':
    flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1], scopes=[
        'https://www.googleapis.com/auth/youtube.upload',
        'https://www.googleapis.com/auth/youtube.readonly'])
    creds = flow.run_local_server(port=0,prompt='consent',access_type='offline')
    owner = channel(creds.token)
    if not creds.refresh_token:
        raise SystemExit('No offline access. Reconnect with Google.')
    print('Verified',HANDLE,owner['id'])
    for key in ('client_id','client_secret','refresh_token'):
        gh('secret','set','YT_'+key.upper(),value=getattr(creds,key))
    gh('variable','set','YT_CHANNEL_ID','--body',owner['id'])
    for slug in ('vmware-precopy-rosa-cutover','openshift-vm-unresponsive-alert'):
        gh('workflow','run','blog-shorts.yml','--ref','main','-f','slug='+slug,'-f','publish=true')
