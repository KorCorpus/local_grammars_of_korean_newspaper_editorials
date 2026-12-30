"""Check that the published tables are complete and well formed. Run: python3 code/check_annotations.py"""
import collections
import re

from common import FORMS, RESPONSIBILITY, read

editorials = {r['editorial_id']: r for r in read('editorials.csv')}
assert len(editorials) == 12576 and set(collections.Counter(r['period'] for r in editorials.values()).values()) == {3144}
rows = read('annotations.csv')
other = collections.Counter()
for r in rows:
    assert r['editorial_id'] in editorials and re.fullmatch(re.escape(r['editorial_id']) + r'-\d{3,}', r['sentence_id']), r
    assert r['speaker'] in ('writer', 'quoted', 'reported') and r['annotation_layer'] in ('form', 'responsibility'), r
    assert r['marker_or_target_text'] or r['annotation_layer'] == 'responsibility', r  # an attribution may have no target in its line
    if r['category_code'] not in (FORMS if r['annotation_layer'] == 'form' else RESPONSIBILITY):
        other[r['annotation_layer'], r['category_code']] += 1
print(f'{len(editorials):,} editorials, {len(rows):,} instances; codes outside the scheme: {dict(other)}')
