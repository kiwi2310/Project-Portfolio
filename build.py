from pathlib import Path
import json,re
root=Path(__file__).resolve().parent
copy={}
for f in [root/'content/home.md',root/'content/about.md']:
    key=None
    for line in f.read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('# '):
            key=line[2:].strip();copy[key]=''
        elif key: copy[key]+=('\n' if copy[key] else '')+line
    copy={k:v.strip() for k,v in copy.items()}
projects=[]
for f in sorted((root/'content/projects').glob('*/project.md')):
    if not re.fullmatch(r'[A-Za-z0-9_-]+',f.parent.name): raise ValueError('Use letters, numbers, hyphens or underscores in folder names')
    p=dict(title=f.parent.name,category='Other',status='In progress',summary='',tools='',detail='',cover='',blocks=[])
    def asset(name):
        if not re.fullmatch(r'(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_.-]+',name) or '..' in name or not (f.parent/name).is_file(): raise ValueError(f'{f}: invalid or missing asset {name}')
        return (f.parent/name).relative_to(root).as_posix()
    lines=f.read_text(encoding='utf-8-sig').splitlines(); body=False; paragraph=[]
    def flush():
        if paragraph: p['blocks'].append(dict(type='text',text='\n'.join(paragraph)));paragraph.clear()
    for line in lines:
        if not body:
            if line=='---': body=True;continue
            if ':' in line:
                k,v=line.split(':',1);k=k.strip().lower();v=v.strip()
                if k in p and k!='blocks': p[k]=asset(v) if k=='cover' and v else v
            continue
        if line.startswith('## '): flush();p['blocks'].append(dict(type='heading',text=line[3:]))
        elif line.startswith(('!photo ','!cad ')):
            flush();kind,rest=line[1:].split(' ',1);name,_,caption=rest.partition('|');p['blocks'].append(dict(type=kind,data=asset(name.strip()),caption=caption.strip()))
        elif line=='---': flush();p['blocks'].append(dict(type='divider'))
        elif not line.strip(): flush()
        else: paragraph.append(line)
    flush();projects.append(p)
(root/'content.generated.js').write_text('window.PORTFOLIO_COPY = '+json.dumps(copy,ensure_ascii=True)+';\nwindow.MARKDOWN_PROJECTS = '+json.dumps(projects,ensure_ascii=True)+';\n',encoding='utf-8')
print(f'Built {len(projects)} text-file projects.')

# V5: only card metadata is included in the initial page.
ids=json.loads((root/'content/projects/index.json').read_text(encoding='utf-8'))
entries=[]
for ident in ids:
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',ident): raise ValueError('Invalid project ID')
    path=root/'content/projects'/ident/'project.json'
    p=json.loads(path.read_text(encoding='utf-8'))
    entries.append({**{k:p.get(k,'') for k in ('title','category','status','summary','cover')}, 'projectFile':path.relative_to(root).as_posix()})
(root/'projects.js').write_text('window.PORTFOLIO_PROJECTS = '+json.dumps(entries,ensure_ascii=True)+';\n',encoding='utf-8')
