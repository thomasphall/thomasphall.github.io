"""Publish a rendered Short only to the configured channel."""
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HANDLE = '@thomasphall'
API = 'https://www.googleapis.com/youtube/v3/'


def request(url, token=None, body=None, headers=None, method=None, session=False):
    headers = dict(headers or {})
    if token:
        headers['Authorization'] = 'Bearer ' + token
    try:
        with urlopen(Request(url, data=body, headers=headers, method=method), timeout=120) as response:
            return response.headers['Location'] if session else json.load(response)
    except HTTPError as error:
        try:
            reason = json.load(error)['error']['errors'][0]['reason']
        except (KeyError, TypeError, ValueError, IndexError):
            reason = 'Check OAuth permissions and API settings'
        raise SystemExit(f'YouTube request failed ({error.code}). {reason}') from None


def channel(token):
    items = request(API+'channels?part=snippet,contentDetails&mine=true', token)['items']
    if len(items) != 1 or items[0]['snippet'].get('customUrl','').lower() != HANDLE:
        raise SystemExit('The authorized channel does not match '+HANDLE)
    return items[0]


def existing(token, playlist, link):
    params = dict(part='snippet,status', playlistId=playlist, maxResults=50)
    while True:
        page = request(API+'playlistItems?'+urlencode(params), token)
        for item in page['items']:
            if link in item['snippet'].get('description','').splitlines():
                return item['snippet']['resourceId']['videoId'], item['status']['privacyStatus']
        if not page.get('nextPageToken'):
            return None
        params['pageToken'] = page['nextPageToken']


def publish(folder, token, channel_id):
    owner = channel(token)
    if owner['id'] != channel_id:
        raise SystemExit('Channel ID changed. Reconnect before uploading.')
    description = (folder/'description.txt').read_text().strip()
    link = next(line for line in description.splitlines() if line.startswith('Read the full article → '))
    if not re.fullmatch(r'Read the full article → https://thomasphall\.github\.io/posts/[a-z0-9-]+/',link):
        raise SystemExit('Unexpected article URL')
    found = existing(token, owner['contentDetails']['relatedPlaylists']['uploads'], link)
    if found:
        print('Already uploaded. Skipping duplicate.')
        return found
    title = description.splitlines()[0].replace('<','').replace('>','')
    if len(title)>100:
        title = title[:99].rsplit(' ',1)[0]+'…'
    metadata = dict(snippet=dict(title=title,description=description.replace('<','').replace('>','')+'\n\n#Shorts #OpenShift',categoryId='28'),
                    status=dict(privacyStatus='public',selfDeclaredMadeForKids=False))
    video = (folder/'short.mp4').read_bytes()
    url = request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
                  token, json.dumps(metadata).encode(), {'Content-Type':'application/json; charset=UTF-8',
                  'X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(video))}, session=True)
    if not url.startswith(('https://www.googleapis.com/','https://youtube.googleapis.com/')):
        raise SystemExit('Unexpected upload endpoint')
    result = request(url,token,video,{'Content-Type':'video/mp4'},method='PUT')
    return result['id'],result['status']['privacyStatus']


if __name__ == '__main__':
    auth = {k:os.environ['YT_'+k.upper()] for k in ('client_id','client_secret','refresh_token')}
    token = request('https://oauth2.googleapis.com/token',body=urlencode(dict(auth,grant_type='refresh_token')).encode())['access_token']
    print('::add-mask::'+token,flush=True)
    video_id, visibility = publish(Path(sys.argv[1]),token,os.environ['YT_CHANNEL_ID'])
    if visibility != 'public':
        raise SystemExit('Video is not public. Check YouTube Studio before retrying.')
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as summary:
        print(f'[YouTube Short](https://www.youtube.com/shorts/{video_id})',file=summary)
