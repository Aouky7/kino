#!/usr/bin/env python3
"""Serve locally generated media through a tiny MacCMS-compatible regression source."""
import argparse
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
from urllib.parse import parse_qs, urlsplit

ROOT = Path('/tmp/rev-kore-stage1/playback-fixture')


def prepare():
    ROOT.mkdir(parents=True, exist_ok=True)
    for episode, frequency in [(1, 440), (2, 660)]:
        subtitle = ROOT / ('episode-' + str(episode) + '.srt')
        subtitle.write_text('1\n00:00:01,000 --> 00:00:43,000\nKore Own regression - episode ' + str(episode) + '\n')
        video = ROOT / ('episode-' + str(episode) + '.mp4')
        if video.is_file():
            continue
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-f', 'lavfi', '-i',
                        'testsrc2=size=320x180:rate=15', '-f', 'lavfi', '-i',
                        'sine=frequency=' + str(frequency) + ':sample_rate=44100', '-f', 'srt', '-i', str(subtitle),
                        '-t', '45', '-map', '0:v', '-map', '1:a', '-map', '2:s', '-c:v', 'libx264',
                        '-preset', 'ultrafast', '-crf', '35', '-pix_fmt', 'yuv420p', '-threads', '2',
                        '-c:a', 'aac', '-b:a', '32k', '-c:s', 'mov_text', '-metadata:s:s:0', 'language=eng',
                        '-movflags', '+faststart', '-y', str(video)], check=True)
    if not (ROOT / 'poster.png').is_file():
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', str(ROOT / 'episode-1.mp4'),
                        '-frames:v', '1', '-threads', '1', '-y', str(ROOT / 'poster.png')], check=True)


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def json_response(self, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        url = urlsplit(self.path)
        base = 'http://127.0.0.1:' + str(self.server.server_port)
        if url.path == '/config.json':
            self.json_response({'sites': [{'key': 'kore_own_regression', 'name': 'Kore Own 回归样片',
                'type': 1, 'api': base + '/api', 'searchable': 1, 'quickSearch': 1, 'filterable': 0}],
                'parses': [], 'lives': [], 'flags': []})
            return
        if url.path.startswith('/api'):
            query = parse_qs(url.query)
            entry = {'vod_id': 'own-demo', 'vod_name': 'Kore Own 回归样片', 'vod_pic': base + '/poster.png',
                     'type_id': '1', 'type_name': '本地测试', 'vod_remarks': '共两集 · 自制画面',
                     'vod_year': '2026', 'vod_actor': '测试图形', 'vod_director': 'Kore Own',
                     'vod_content': '本地生成的45秒样片，用于搜索、切集、字幕与续播回归。',
                     'vod_play_from': '本地直连', 'vod_play_url': '第一集$' + base + '/episode-1.mp4#第二集$' + base + '/episode-2.mp4'}
            keyword = query.get('wd', [''])[0]
            entries = [entry] if not keyword or keyword.casefold() in entry['vod_name'].casefold() else []
            self.json_response({'code': 1, 'msg': 'ok', 'page': 1, 'pagecount': 1, 'limit': '20', 'total': len(entries),
                                'class': [{'type_id': '1', 'type_name': '本地测试'}], 'list': entries})
            return
        allowed = {'/episode-1.mp4': 'video/mp4', '/episode-2.mp4': 'video/mp4',
                   '/episode-1.srt': 'application/x-subrip', '/episode-2.srt': 'application/x-subrip', '/poster.png': 'image/png'}
        if url.path not in allowed:
            self.send_error(404)
            return
        path = ROOT / url.path.lstrip('/')
        size, start, stop = path.stat().st_size, 0, path.stat().st_size - 1
        requested = self.headers.get('Range')
        if requested:
            try:
                unit, value = requested.split('=', 1)
                first, last = value.split('-', 1)
                assert unit == 'bytes' and ',' not in value
                if first:
                    start, stop = int(first), int(last) if last else size - 1
                else:
                    start, stop = max(0, size - int(last)), size - 1
                assert 0 <= start <= stop < size
            except (ValueError, AssertionError):
                self.send_response(416)
                self.send_header('Content-Range', 'bytes */' + str(size))
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
        self.send_response(206 if requested else 200)
        self.send_header('Content-Type', allowed[url.path])
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(stop - start + 1))
        if requested:
            self.send_header('Content-Range', 'bytes ' + str(start) + '-' + str(stop) + '/' + str(size))
        self.end_headers()
        if self.command == 'HEAD':
            return
        try:
            with path.open('rb') as media:
                media.seek(start)
                remaining = stop - start + 1
                while remaining:
                    data = media.read(min(65536, remaining))
                    if not data:
                        break
                    self.wfile.write(data)
                    remaining -= len(data)
        except (BrokenPipeError, ConnectionResetError):
            pass


def self_check():
    import http.client
    import threading
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        client = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        client.request('GET', '/config.json')
        response = client.getresponse()
        assert response.status == 200 and json.loads(response.read())['sites'][0]['type'] == 1
        client.request('GET', '/api?wd=Kore&ac=detail')
        response = client.getresponse()
        assert json.loads(response.read())['list'][0]['vod_id'] == 'own-demo'
        client.request('GET', '/episode-1.mp4', headers={'Range': 'bytes=4-19'})
        response = client.getresponse()
        assert response.status == 206 and response.read() == (ROOT / 'episode-1.mp4').read_bytes()[4:20]
        client.request('GET', '/episode-1.mp4', headers={'Range': 'bytes=999999999-'})
        response = client.getresponse()
        assert response.status == 416 and response.read() == b''
        client.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    print('PASS: source JSON, search, media byte ranges and invalid range', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--serve', action='store_true')
    parser.add_argument('--port', type=int, default=18765)
    args = parser.parse_args()
    prepare()
    self_check()
    if args.serve:
        print('Fixture source: http://127.0.0.1:' + str(args.port) + '/config.json', flush=True)
        ThreadingHTTPServer(('127.0.0.1', args.port), Handler).serve_forever()

if __name__ == '__main__':
    main()
