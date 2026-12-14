import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import youtube_publish as yt


class TestUpload(unittest.TestCase):
    @patch('youtube_publish.request')
    def test_upload(self, api):
        owner = {'items':[{'id':'expected','snippet':{'customUrl':'@thomasphall'},
                           'contentDetails':{'relatedPlaylists':{'uploads':'list'}}}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            link = 'Read the full article → https://thomasphall.github.io/posts/example/'
            (path/'description.txt').write_text('Example\n\n'+link)
            (path/'short.mp4').write_bytes(b'example')
            api.return_value = owner
            with self.assertRaises(SystemExit):
                yt.publish(path,'token','wrong')
            api.side_effect = [owner, {'items':[]}, 'https://www.googleapis.com/upload/test',
                               {'id':'video','status':{'privacyStatus':'public'}}]
            self.assertEqual(yt.publish(path,'token','expected'),('video','public'))
            self.assertEqual(api.call_args.kwargs['method'],'PUT')
            api.side_effect = [owner,{'items':[], 'nextPageToken':'next'},
                               {'items':[{'snippet':{'description':link,'resourceId':{'videoId':'old'}},
                                          'status':{'privacyStatus':'private'}}]}]
            self.assertEqual(yt.publish(path,'token','expected'),('old','private'))
