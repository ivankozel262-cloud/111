"""Запускает каждый блок кода с листа tools/kege/NN.html и сверяет печать с ответом в последнем комментарии (# 19, # первое: 26, # последнее: 24).
Запуск из корня: python3 tools/kege/run_sheet.py tools/kege/15.html"""
import html, re, subprocess, sys
src = open(sys.argv[1], encoding='utf-8').read()
blocks = re.findall(r'<pre class="code">(.*?)</pre>', src, re.S)
bad = 0
for i, b in enumerate(blocks, 1):
    code = html.unescape(re.sub(r'</?[bi]>', '', b))
    want = re.findall(r'#\s*(?:первое:|последнее:)?\s*(-?\d+)\s*(?:—.*)?$', code.strip().splitlines()[-1])
    r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=300)
    out = r.stdout.split()
    note = code.strip().splitlines()[-1]
    if r.returncode != 0:
        ok = False
    elif 'первое' in note:
        ok = out and out[0] == want[0]
    elif 'последнее' in note:
        ok = out and out[-1] == want[0]
    else:
        ok = out == want
    bad += not ok
    print('ok' if ok else 'XX', i, 'ожидал', want, 'вывод', out[:4], '…' if len(out) > 4 else '', r.stderr[-200:])
print('ошибок:', bad, 'из', len(blocks))
