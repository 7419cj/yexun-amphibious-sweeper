from pathlib import Path
import fitz
P=Path(__file__).resolve().parent;out=P.parent/'shared/downloads';out.mkdir(parents=True,exist_ok=True)
doc=fitz.open()
for f in sorted(P.glob('叶巡_*.pdf')):
 with fitz.open(f) as part:doc.insert_pdf(part)
assert len(doc)==2
for p in doc:
 assert abs(p.rect.width*25.4/72-297)<.02 and abs(p.rect.height*25.4/72-420)<.02
 for blk in p.get_text('dict')['blocks']:
  for l in blk.get('lines',[]):
   for a in l['spans']:assert a['bbox'][0]>6 and a['bbox'][2]<p.rect.width-6
doc.set_metadata({'title':'叶巡｜水陆两栖落叶清扫机','subject':'创新设计思维实践 · A3 产品设计展板 · L'})
doc.save(out/'Yexun_L_A3.pdf',garbage=4,deflate=True)
