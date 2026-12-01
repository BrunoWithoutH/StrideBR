"""Isolated image check; ephemeral loopback port, inert upload fixtures, no DB."""
import json
import os
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

def docker(*args):
    return subprocess.check_output(['docker',*args], text=True, stderr=subprocess.PIPE).strip()

name = 'stridebr-security-probe-' + uuid.uuid4().hex[:8]
with tempfile.TemporaryDirectory(prefix='stridebr-security-apache-') as directory:
    root = Path(directory)
    root.chmod(0o755)
    uploads = root/'uploads'
    uploads.mkdir(mode=0o755)
    for filename in ['avatar.php.jpg','avatar.PHTML.png','file.phar','file.cgi','file.py','file.sh','file.shtml']:
        (uploads/filename).write_text('inert non-executable test fixture')
    (uploads/'valid.txt').write_text('inert fixture')
    probe = root/'probe.php'
    probe.write_text('''<?php
if (isset($_GET['https'])) $_SERVER['HTTPS']='on';
require_once '/var/www/html/src/includes/app.php';
require_once '/var/www/html/src/includes/http_headers.php';
stridebr_start_session(); stridebr_send_security_headers();
header('Content-Type: application/json');
echo json_encode(['version'=>PHP_VERSION,'sapi'=>PHP_SAPI,'upload_progress'=>(bool)ini_get('session.upload_progress.enabled'),'upload_error'=>$_FILES['file']['error']??null,'upload_bytes'=>$_FILES['file']['size']??null]);
''')
    started = False
    try:
        docker('run','--rm','-d','--name',name,'--read-only','--security-opt','no-new-privileges:true','--tmpfs','/tmp:mode=1777','--tmpfs','/var/run/apache2','--tmpfs','/var/lock/apache2','-p','127.0.0.1::80','-v',str(uploads)+':/var/www/html/public/uploads:ro','-v',str(probe)+':/var/www/html/public/__security_probe.php:ro',os.getenv('STRIDEBR_TEST_IMAGE','stridebr-app'))
        started = True
        address = docker('port',name,'80/tcp')
        base = 'http://'+address
        def request(path, method='GET', data=None, headers=None):
            try:
                return urllib.request.urlopen(urllib.request.Request(base+path, method=method, data=data, headers=headers or {}),timeout=8)
            except urllib.error.HTTPError as error:
                return error
        for _ in range(30):
            try:
                if request('/health.php').status == 200: break
            except OSError: pass
            time.sleep(.2)
        response = request('/__security_probe.php')
        if response.status != 200:
            raise AssertionError((response.status, docker('logs',name)))
        body = response.read()
        assert body.startswith(b'{'), body[:600]
        payload = json.loads(body)
        assert payload['sapi']=='apache2handler' and not payload['upload_progress'],payload
        assert 'X-Powered-By' not in response.headers
        assert response.headers['Server']=='Apache'
        for key in ['Content-Security-Policy','X-Frame-Options','X-Content-Type-Options','Referrer-Policy','Permissions-Policy']:
            assert len(response.headers.get_all(key, []))==1, key
        cookie = response.headers['Set-Cookie']
        assert 'HttpOnly' in cookie and 'SameSite=Lax' in cookie and 'path=/' in cookie and 'secure' not in cookie.lower()
        assert 'secure' in request('/__security_probe.php?https=1').headers['Set-Cookie'].lower()
        assert request('/__security_probe.php','TRACE').status in [403,405]
        for file in uploads.iterdir():
            expected = 200 if file.name=='valid.txt' else 403
            assert request('/uploads/'+file.name).status==expected,file.name
        # Larger than PHP's old 2 MiB default, under the application's limit.
        boundary = 'StrideBRSecurityBoundary'
        body = ('--'+boundary+'\r\nContent-Disposition: form-data; name="file"; filename="normal.txt"\r\nContent-Type: text/plain\r\n\r\n').encode()+b'a'*(3*1024*1024)+('\r\n--'+boundary+'--\r\n').encode()
        uploaded = json.loads(request('/__security_probe.php','POST',body,{'Content-Type':'multipart/form-data; boundary='+boundary}).read())
        assert uploaded['upload_error']==0 and uploaded['upload_bytes']==3*1024*1024, uploaded
        assert docker('exec',name,'php','scripts/runtime_security_check.php').startswith('PASS')
        print('PASS: PHP '+payload['version']+' mod_php, read-only image, health, headers, HTTP/HTTPS cookie policy, TRACE blocked, 7 inert executable/double extensions denied, normal 3 MiB multipart upload')
    finally:
        if started: docker('stop',name)
