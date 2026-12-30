import duckdb,json,re,csv
from pathlib import Path
O=Path('data/pilot/census'); assert not (O/'N123.txt').exists()
ix=json.loads((O/'index.json').read_text()); keys={d['key'] for d in ix}
have={r['date'][:10] for r in csv.DictReader(open(O/'aggregate_docs.csv',encoding='utf-8-sig')) if r['doc'][0]=='N'}
split=lambda s:[p.strip() for p in re.split(r'(?<=[.?!])(?<!\d\.)\s+|(?<=다\.)|<NEWLINE>|\n',s) if p and p.strip()]
c=duckdb.connect(); c.execute('set enable_progress_bar=false')
q=c.execute("select article_id,substr(cast(date as varchar),1,10) d,title,cleaned_content from 'raw/NNL.parquet' where press like '%동아%' and cast(date as varchar) between '1937-07-08' and '1937-12-31 99' and cast(page_no as varchar)='3' and length(cleaned_content) between 300 and 6000 order by 2,1").fetchall()
q=[r for r in q if r[1] not in have and r[0] not in keys]
base=1+max(int(d['doc'][1:]) for d in ix if d['doc'][0]=='N'); ch=[];size=0;n=122
for i,(k,d,t,x) in enumerate(q):
    s=split((t or '')+'\n'+x); did=f'N{base+i}'
    b=f'### {did} {d}\n'+''.join(f'{did}-{j:03d}\t'+re.sub(r'[\t\n]',' ',y)+'\n' for j,y in enumerate(s)); ch.append(b); size+=len(b)
    ix.append({'doc':did,'key':k,'date':d,'event':'1937 중일전쟁','sentences':len(s),'chars':sum(map(len,s))})
    if size>50000 or i==len(q)-1:
        n+=1; (O/f'N{n:03d}.txt').write_text(''.join(ch)); ch=[];size=0
(O/'index.json').write_text(json.dumps(ix,ensure_ascii=False)); print(len(q),'N123~N%03d'%n,base)
