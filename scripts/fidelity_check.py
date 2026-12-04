"""Convert every PSD under a folder and pixel-check the results.

Usage: python scripts/fidelity_check.py path/to/psd-tools/tests/psd_files out/
"""
import sys, glob, json, io, zipfile, time
from pathlib import Path
from PIL import Image, ImageChops
from psd_liberator.core import convert, write_ora, manifest
root=Path(sys.argv[1]); out=Path(sys.argv[2])
files=sorted(glob.glob(str(root/'**/*.ps[db]'),recursive=True))
ok=fail=0; results=[]; t=time.time()
def over_white(im):
    bg=Image.new('RGBA',im.size,(255,255,255,255)); bg.alpha_composite(im.convert('RGBA')); return bg.convert('RGB')
for f in files:
    name=str(Path(f).relative_to(root)).replace('/','__')
    try: res=convert(f)
    except Exception as e: fail+=1; print('FAIL',name,e); continue
    ok+=1; o=out/(name+'.ora'); write_ora(res,o)
    m=manifest(res)
    def flat(ns):
        for n in ns:
            yield n; yield from flat(n.get('children',[]))
    nodes=list(flat(m['layers']))
    simple = nodes and all(n['blend'] in('normal','pass_through') and not n.get('manifest_only') and not n['clipped'] for n in nodes)
    if not simple: continue
    z=zipfile.ZipFile(o)
    W,H=res.width,res.height; canvas=Image.new('RGBA',(W,H))
    def draw(ns, op=1.0):
        for n in reversed(ns):
            if not n['visible']: continue
            o2=op*n['opacity']
            if 'children' in n: draw(n['children'],o2); continue
            if 'file' not in n: continue
            im=Image.open(io.BytesIO(z.read('data/'+n['file']))).convert('RGBA')
            if o2<1: im.putalpha(im.getchannel('A').point(lambda p:int(p*o2)))
            L=Image.new('RGBA',(W,H)); L.paste(im,(n['x'],n['y'])); canvas.alpha_composite(L)
    draw(m['layers'])
    merged=Image.open(io.BytesIO(z.read('mergedimage.png')))
    d=ImageChops.difference(over_white(canvas),over_white(merged))
    h=d.histogram(); mean=sum((i%256)*c for i,c in enumerate(h))/(3*W*H)
    results.append((round(mean,2),name))
print(f'converted {ok}/{len(files)}, failed {fail}, {time.time()-t:.0f}s')
results.sort()
print('pixel-checked',len(results),'| exact-ish (<1):',sum(r<1 for r,_ in results),'| <3:',sum(r<3 for r,_ in results))
[print(r) for r in results if 1<=r[0]<84]
