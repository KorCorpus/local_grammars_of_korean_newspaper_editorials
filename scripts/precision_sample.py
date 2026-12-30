"""두 번째 정독에서 추가된 책임 귀속 행이 타당한지 가려 보는 표본. 추가 행과 원래 행을 시기마다 같은 수로 섞고 출처는 key에만 둔다.
실행: python3 scripts/precision_sample.py  → balanced_full/precision/{KIND}_sample.txt, R_key.csv"""
import csv
import random
import sys
from pathlib import Path

B = Path(__file__).resolve().parent.parent / 'data/pilot/census/balanced_full'
N = 40  # 시기와 출처마다
KIND = sys.argv[1] if sys.argv[1:] else "R"  # R 또는 형태 코드(예: G06)
PART = "R" if KIND == "R" else "A" if KIND in ("G01", "G02", "G03", "G05", "G07") else "B"
mine = lambda r: r[0] == "R" if KIND == "R" else r[0] == "G" and r[2] == KIND
random.seed(20261230)
with open(B / 'key.csv', encoding='utf-8-sig') as f:
    per = {r['id']: r['period'] for r in csv.DictReader(f)}
pool = {}
for p in sorted((B / 'recall').glob(f"*_{PART}.tsv")):
    c = p.stem[:4]
    text = dict(l.split('\t', 1) for l in (B / f'{c}.txt').read_text().split('\n') if '\t' in l)
    ids = list(text)
    edits = [l.split('\t') for l in p.read_text().split('\n') if l]
    gone = {tuple(e[1:]) for e in edits if e[0] == '-'}
    rows = [('추가', tuple(e[1:])) for e in edits if e[0] == "+" and mine(e[1:])]
    rows += [('원래', r) for r in (tuple(l.split('\t')) for l in (B / f'both/{c}.tsv').read_text().split('\n') if l) if mine(r) and r not in gone]
    for src, r in rows:
        k = ids.index(r[1])
        ctx = [text[i] for i in ids[max(0, k - 2):k] if i[:6] == r[1][:6]]
        pool.setdefault((per[r[1][:6]], src), []).append((r, ctx, text[r[1]]))
pick = [(k, x) for k in sorted(pool) for x in random.sample(pool[k], min(N, len(pool[k])))]
random.shuffle(pick)
(B / 'precision').mkdir(exist_ok=True)
with open(B / f'precision/{KIND}_key.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['id', 'period', 'source', 'line', 'type', 'target', 'speaker'])
    out = []
    for n, ((p, src), (r, ctx, t)) in enumerate(pick, 1):
        w.writerow([f'V{n:03d}', p, src, r[1], r[2], r[3], r[4]])
        out.append(f'## V{n:03d}\n앞줄: {" / ".join(ctx) or "-"}\n해당 줄: {t}\n판정: 유형 {r[2].removeprefix("N:")}, 대상 {r[3]}, 화자 {r[4]}\n')
(B / f'precision/{KIND}_sample.txt').write_text('\n'.join(out))
print(len(pick), {k: len(v) for k, v in pool.items()})
