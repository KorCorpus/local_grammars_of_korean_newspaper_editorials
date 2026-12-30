"""논설 안에서 형태가 나타나는 위치(앞 20%, 끝 20%). 실행: python3 scripts/lg_position.py"""
import re,collections
pos=collections.defaultdict(list)
for b in 'ABCDE':
    docs=collections.defaultdict(list)
    for l in open(f'data/pilot/close/p{b}.tsv').read().split('\n'):
        if l: r=l.split('\t'); docs[r[0].split('-')[0]].append(r[1])
    for d in docs.values():
        n=len(d)
        for i,c in enumerate(d):
            for g in re.findall(r'G\d\d',c): pos[b,g].append(i/max(n-1,1))
for g in ['G01','G02','G03','G04','G06','G07','G08','G12']:
    print(g,' '.join(f"{b}: 앞{100*sum(p<.2 for p in pos[b,g])/len(pos[b,g]):.0f}/끝{100*sum(p>=.8 for p in pos[b,g])/len(pos[b,g]):.0f}(n={len(pos[b,g])})" for b in 'ABCDE'))
