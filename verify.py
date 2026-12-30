"""Check the files named by SHA256SUMS.txt. Uses Python 3.9+ and no network."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parent
def main():
    items={}
    for line in (root/'SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
        digest,sep,filename=line.partition('  ')
        if not sep or len(digest)!=64 or not filename or filename in items:
            raise ValueError('Malformed or duplicate manifest entry')
        path=(root/filename).resolve()
        if root not in path.parents:
            raise ValueError('Non-local path')
        items[filename]=(digest,path)
    if not items:
        raise ValueError('Empty manifest')
    names=[s.replace('\\','/').removeprefix('./') for s in sys.argv[1:]] or list(items)
    errors=0
    for name in names:
        if name not in items:
            print('Unknown file',name)
            errors+=1
            continue
        expected,path=items[name]
        try:
            with path.open('rb') as f:
                h=hashlib.sha256()
                for chunk in iter(lambda:f.read(1024*1024),b''):
                    h.update(chunk)
            if h.hexdigest()!=expected:
                print('SHA-256 mismatch',name)
                errors+=1
        except OSError as exc:
            print('Cannot read',name,exc)
            errors+=1
    print(f'Checked {len(names)} files. Mismatches or missing files: {errors}.')
    return 1 if errors else 0
if __name__=='__main__':
    raise SystemExit(main())
