# Adds 3D-text "marks" (section numerals, part-opener words) to marks.json.
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from textpath import text_path
P = os.path.join(os.path.dirname(__file__), 'marks.json')
M = json.load(open(P))

def word(chars, key, colors, gap=0.0):
    texts, x = [], 0.0
    for ch, col in zip(chars, colors):
        tp = text_path(ch, key, 100)
        b = tp['bounds']
        texts.append({'kind': 'text', 'text': ch, 'font': key, 'size': 100.0, 'color': col, 'd': tp['d'],
                      'tf': [1.0, x, 0.0], 'bbox': [x + b[0], b[1], x + b[2], b[3]]})
        x += tp['w'] + gap * 100
    return {'els': [], 'texts': texts, 'bg': None, 'area': [0, -100, x, 30]}

for i in range(1, 7):
    M[f'num0{i}'] = word(['0', str(i)], 'unb9', ['#111111', '#FF5B37'], gap=-0.02)
M['num50'] = word(['5', '0'], 'unb9', ['#FF5B37', '#2E3BFF'], gap=-0.03)
# Arabic words: shape whole word (joining), single item
for k, w in {'w_theory': 'الأسس', 'w_studies': 'الهوية', 'w_delivery': 'التسليم', 'w_logo': 'شعار'}.items():
    tp = text_path(w, 'alx9', 100); b = tp['bounds']
    M[k] = {'els': [], 'texts': [{'kind': 'text', 'text': w, 'font': 'alx9', 'size': 100.0, 'color': '#111111', 'd': tp['d'], 'tf': [1.0, 0, 0], 'bbox': b}], 'bg': None, 'area': b}
json.dump(M, open(P, 'w'))
print('ok', [k for k in M if k.startswith(('num', 'w_'))])
