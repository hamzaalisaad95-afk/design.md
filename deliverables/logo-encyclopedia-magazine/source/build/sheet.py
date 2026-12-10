import sys, glob, os
from PIL import Image
STAGE={1:'#2E3BFF',2:'#FF5B37',3:'#0F1E1B',4:'#00A47C',5:'#130F2B',6:'#D4FF3A'}
import json
d=json.load(open(os.path.join(os.path.dirname(__file__),'content.json')))
sec={('c%s'%c['num']):c['section'] for c in d['categories']}
files=sys.argv[2:]; out=sys.argv[1]
tw=420; ims=[]
for f in files:
    im=Image.open(f).convert('RGBA'); im.thumbnail((tw,tw))
    k=os.path.basename(f)[:3]
    bg=Image.new('RGBA',im.size,STAGE.get(sec.get(k),'#888888')); bg.alpha_composite(im); ims.append(bg.convert('RGB'))
cols=4; h=max(i.size[1] for i in ims)
sheet=Image.new('RGB',(tw*cols,h*((len(ims)+cols-1)//cols)),'white')
for i,im in enumerate(ims): sheet.paste(im,((i%cols)*tw,(i//cols)*h))
sheet.save(out); print(sheet.size)
