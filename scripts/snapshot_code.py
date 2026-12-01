#!/usr/bin/env python3
"""Export code only as tar.gz, preserving Unix file modes without following symlinks."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {'.git','vendor','node_modules','backups','backup','dumps','uploads','storage','.ssh','.aws','.codex','__pycache__','screenshots','reports','tokens','secrets','tmp','temp'}
SUFFIXES = {'.pem','.key','.p12','.pfx','.dump','.log','.tmp','.bak','.zip','.gz','.tar','.pyc'}


def include(path):
    name = path.name.lower()
    if any(part.lower() in EXCLUDED for part in path.parts) or (ROOT / path).is_symlink(): return False
    if path.name == '.env.example': return True
    if name == '.env' or name.startswith('.env.') or name in {'token','tokens','token.json','tokens.json','credentials.json'}: return False
    if path.suffix.lower() in SUFFIXES or any(word in name for word in ['private-key','credentials','access-token','database-dump']): return False
    if path.suffix.lower() == '.sql' and not str(path).startswith('src/database/'): return False
    return not (ROOT / path).is_symlink() and (ROOT / path).is_file()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('/tmp') / ('stridebr-code-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'.tar.gz'))
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    raw = subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'], cwd=ROOT)
    files = sorted({Path(p.decode()) for p in raw.split(b'\0') if p and include(Path(p.decode()))})
    if args.list:
        print('\n'.join(map(str, files))); return
    with tarfile.open(args.output, 'x:gz') as archive:
        for path in files: archive.add(ROOT / path, arcname=str(path), recursive=False)
    print(f'{args.output}: {len(files)} files; Unix modes preserved')

if __name__ == '__main__': main()
