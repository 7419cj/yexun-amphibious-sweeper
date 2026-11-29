from pathlib import Path
P=Path(__file__).resolve().parent
for name in ('helpers','page1','page2'):
 if name=='page1':
  for k,vv in json.loads((P/'annotations.json').read_text()).items():
   if k!='bounds_mm':views[k]={'anchors':vv}
 exec(compile((P/(name+'.py')).read_text(),name+'.py','exec'))
