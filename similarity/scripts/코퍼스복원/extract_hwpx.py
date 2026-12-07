import zipfile,re,html,sys,pathlib
src=pathlib.Path(sys.argv[1])
z=zipfile.ZipFile(src)
out=[]
for n in sorted(x for x in z.namelist() if re.match(r'Contents/section\d+\.xml',x)):
    s=z.read(n).decode('utf-8')
    s=s.replace('</hp:p>','@@P@@').replace('</hp:tc>',' | ').replace('</hp:tr>','@@ROW@@')
    s=re.sub(r'<[^>]+>','',s)
    out.append(html.unescape(s))
t=''.join(out).replace('@@ROW@@','\n').replace('@@P@@','\n')
t=re.sub(r'[ \t]+',' ',t)
print('\n'.join(l.rstrip() for l in t.split('\n')))
