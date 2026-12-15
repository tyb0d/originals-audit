"""Compare source files with local originals. Python 3.10+, standard library only."""
import argparse, csv, hashlib, html, os, stat, sys, zipfile
from collections import Counter, defaultdict
from pathlib import Path

def hash_stream(stream):
    h = hashlib.sha256()
    size = 0
    while chunk := stream.read(1024 * 1024):
        size += len(chunk)
        h.update(chunk)
    if not size:
        raise ValueError("Empty file")
    return h.hexdigest()

def files(root):
    if root.is_file():
        yield root, root.name, ''
        return
    errors = []
    for parent, dirs, names in os.walk(root, onerror=errors.append):
        dirs.sort()
        for name in dirs[:]:
            p = Path(parent)/name
            if p.is_symlink():
                dirs.remove(name)
                yield p, str(p.relative_to(root)), 'Skipped linked directory'
        for name in sorted(names):
            p = Path(parent)/name
            yield p, str(p.relative_to(root)), ''
    for err in errors:
        yield root, str(err.filename), type(err).__name__

def record(label, opener):
    try:
        with opener() as stream:
            return label, hash_stream(stream), ''
    except Exception as exc:
        return label, '', type(exc).__name__ + ': ' + str(exc)

def entries(root, source):
    for p,name,warning in files(root):
        try:
            if warning or not stat.S_ISREG(p.lstat().st_mode):
                yield name, '', warning or 'Skipped link or special file'
            elif source and p.suffix.lower()=='.zip':
                with zipfile.ZipFile(p) as z:
                    n = 0
                    for pos,info in enumerate(z.infolist(),1):
                        if info.is_dir():
                            continue
                        n += 1
                        label = f'{name} [{pos}] / {info.filename}'
                        yield record(label,lambda: z.open(info))
                    if not n:
                        yield name, '', 'Empty archive'
            else:
                yield record(name,lambda: p.open('rb'))
        except Exception as exc:
            yield name, '', type(exc).__name__ + ': ' + str(exc)

def compare(sources,dest):
    roots = [Path(x).resolve(strict=True) for x in [*sources,dest]]
    for i,a in enumerate(roots):
        if not a.is_dir() and not (a.is_file() and a.suffix.lower()=='.zip'):
            raise ValueError('Expected a folder or source ZIP')
        for b in roots[:i]:
            if a==b or a in b.parents or b in a.parents:
                raise ValueError('Select separate, non-overlapping inputs')
    if not roots[-1].is_dir():
        raise ValueError('Destination must be a folder of originals')
    index = defaultdict(list)
    rows = []
    for path,key,error in entries(roots[-1],False):
        if error:
            rows.append(('Destination issue',path,error,''))
        else:
            index[key].append(path)
    seen = {}
    for i,root in enumerate(roots[:-1],1):
        count = 0
        for name,key,error in entries(root,True):
            count += 1
            label = f'{i} · {root.name} / {name}' if root.is_dir() else f'{i} · {name}'
            if error:
                rows.append(('Unreadable',label,error,''))
                continue
            hits = index.get(key)
            status = 'Matched' if hits else 'Unmatched'
            detail = ' | '.join(hits) if hits else 'No equal hash in readable destination files'
            if name.lower().endswith(('.json','.xmp','.aae')):
                status = 'Sidecar'
            if key in seen:
                detail += ' • Same content as ' + seen[key]
                if status=='Matched':
                    status = 'Repeated match'
            seen.setdefault(key,label)
            rows.append((status,label,detail,key))
        if not count:
            rows.append(('Unreadable',root.name,'No source entries',''))
    if not index:
        rows.append(('Destination issue',roots[-1].name,'No readable destination files',''))
    return rows

def reports(rows,out):
    out.mkdir(parents=True, exist_ok=False)
    header = ('Result','Input','Evidence','SHA-256')
    with (out/'audit.csv').open('x',newline='',encoding='utf-8-sig',errors='replace') as f:
        w = csv.writer(f)
        w.writerow(header)
        for row in rows:
            w.writerow(["'"+v if v.lstrip().startswith(('=','+','-','@')) or v.startswith(('\t','\r','\n')) else v for v in row])
    counts = Counter(r[0] for r in rows)
    with (out/'audit.html').open('x',encoding='utf-8',errors='replace') as f:
        f.write("""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>Originals audit</title>
<style>body{font:16px/1.5 system-ui;max-width:920px;margin:5% auto;padding:16px;color:#17324a;background:#f5f7fa}details{padding:12px;background:white;border-bottom:1px solid #dae2eb;overflow-wrap:anywhere}summary{cursor:pointer}h2{font-size:18px;color:#00695e}a{display:inline-block;background:#dcefe9;color:#14584f;padding:8px 12px;margin:2px;border-radius:9px}code{font-size:13px}</style><h1>Originals audit</h1><p>Each match has the same SHA-256 as a readable destination file. Unmatched files may include edited copies and non-media. Sidecars are listed separately. Keep your backups. This report cannot authorize deletion.</p>""")
        groups = ['Destination issue','Unreadable','Unmatched','Sidecar','Repeated match','Matched']
        for i,s in enumerate(groups):
            if counts[s]:
                f.write(f'<a href="#g{i}">{s} · {counts[s]}</a>')
        for i,s in enumerate(groups):
            if not counts[s]: continue
            f.write(f'<h2 id="g{i}">{s} · {counts[s]}</h2>')
            for status,path,detail,key in rows:
                if status==s:
                    f.write(f'<details><summary>{html.escape(path)}</summary><p>{html.escape(detail)}</p><code>{key}</code></details>')
        f.write('</html>')
    return counts

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('sources',nargs='+',type=Path)
    p.add_argument('--originals',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path,help='New directory outside all inputs')
    a = p.parse_args()
    try:
        out = a.out.resolve()
        if out.exists() or any(x.resolve() in out.parents for x in [*a.sources,a.originals]):
            raise ValueError('Use a new report directory outside your inputs')
        counts = reports(compare(a.sources,a.originals),out)
        print(dict(counts),out/'audit.html')
        return 1 if any(counts[s] for s in ['Unreadable','Destination issue','Unmatched']) else 0
    except (OSError,ValueError) as exc:
        p.error(str(exc))

if __name__=='__main__':
    sys.exit(main())
