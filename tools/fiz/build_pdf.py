"""PDF для печати: «Электродинамика — теория по заданиям 11–15» (ч/б, A4).

Те же куски и та же раскладка, что у страницы в приложении (PLAN и layout() в build_theory.py), но набор —
LaTeX, как у PDF «Электродинамика — конспект»: тот же preamble.tex, рамки, пометки ■ и ◇.
Рисунки — исходные TikZ из konspekt.tex (схема в ширину листа, графики контура парами).
Задания 11, 12, 13 начинаются с новой страницы, 14–15 — сразу за №13; в колонтитуле — номер задания.

Запуск из корня репозитория:  python3 tools/fiz/build_pdf.py [куда.pdf]
Нужен xelatex. В приложение PDF не входит.
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_theory as B   # noqa: E402

DIR = B.DIR
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else DIR / 'Электродинамика_ЕГЭ_теория_по_заданиям.pdf'
ORIG = B.SRC.read_text(encoding='utf-8')
CENTERS = re.findall(r'\\begin\{center\}.*?\\end\{center\}', ORIG, re.S)   # схема, графики контура
assert len(CENTERS) == 2
PICS = re.findall(r'\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}', CENTERS[1], re.S)
assert len(PICS) == 2
PICS = [x.replace('height=3.1cm', 'height=2.7cm').replace('height=2.9cm', 'height=2.6cm')    # пониже
         .replace('width=0.52\\linewidth', 'width=0.48\\linewidth').replace('xshift=6mm', 'xshift=13mm')  # подписи не налезают
        for x in PICS]
# Первая страница — как в PDF-конспекте: рамка с пометками, схема, «Идея», таблицы величин в два столбца
HEAD = ORIG[ORIG.index('\\begin{key}'):ORIG.index('%=====')]


def table(raw):
    return ('{\\renewcommand{\\arraystretch}{1.15}\\small\\noindent\n\\begin{tabularx}' + raw.strip()
            + '\n\\end{tabularx}\\par}\n')


def fig(group):
    names = [e['n'] for e in group]
    if names == ['01']:
        return CENTERS[0] + '\n'
    if names == ['02', '03']:
        return '\\begin{center}\n' + PICS[0] + '\n\\end{center}\n'
    if names == ['04', '05']:
        return '\\begin{center}\n' + PICS[1] + '\n\\end{center}\n'
    raise ValueError('рисунки идут не парами: ' + str(names))


def tex_els(els):
    out, i = [], 0
    while i < len(els):
        e, k, j = els[i], els[i]['k'], i + 1
        if k in ('fr', 'li', 'trow', 'fig'):
            while j < len(els) and els[j]['k'] == k and (k != 'li' or els[j]['list'] == e['list']) \
                    and (k != 'fig' or '01' not in (e['n'], els[j]['n'])):
                j += 1
        grp = els[i:j]
        if k == 'p':
            nxt = els[j]['k'] if j < len(els) else ''
            if nxt in ('table', 'trow'):            # подпись не отрывается от таблицы
                out.append('\\Needspace{14\\baselineskip}')
            elif nxt == 'li':
                out.append('\\Needspace{4\\baselineskip}')
            out.append(e['tex'].strip() + '\\par\n')
        elif k == 'note':
            out.append('{\\small\\itshape ' + e['tex'] + '}\\par\n')
        elif k == 'fl':
            out.append('\\par\\smallskip{\\large ' + e['tex'] + '}\\par\\smallskip\n')
        elif k == 'li':
            env = 'itemize' if e['list'] == 'ul' else 'enumerate'
            out.append(f'\\begin{{{env}}}\n' + ''.join('\\item ' + x['tex'].strip() + '\n' for x in grp) + f'\\end{{{env}}}\n')
        elif k == 'fr':
            out.append('\\begin{ft}\n' + '\\rr\n'.join(x['tex'] for x in grp) + '\n\\end{ft}\n')
        elif k == 'key':
            out.append('\\begin{key}\n' + e['b']['raw'].strip() + '\n\\end{key}\n')
        elif k == 'table':
            out.append(table(e['b']['raw']))
        elif k == 'trow':
            rows = ' \\\\\\specialrule{0.25pt}{1pt}{1pt}\n'.join(x['tex'] for x in grp)
            out.append(table(e['head_raw'] + '\n\\toprule\n' + rows + ' \\\\\n\\bottomrule'))
        elif k == 'fig':
            out.append(fig(grp))
        i = j
    return ''.join(out)


def document():
    title_tex, parts, _ = B.layout()
    doc = [
        '\\documentclass[10pt]{article}',
        '\\input{preamble}',
        '\\fancyhead[L]{\\sffamily\\small Электродинамика ЕГЭ · теория по заданиям 11–15}',
        '\\fancyhead[R]{\\sffamily\\small\\rightmark\\quad\\thepage}',
        '\\begin{document}',
        '\\RaggedRight',
        '\\markright{Общее}',
        '{\\sffamily\\bfseries\\LARGE ' + title_tex + ' — по заданиям 11–15}\\par\\vspace{1pt}',
        '{\\sffamily Теория для заучивания · конспект по 12-часовому вебинару Профиматики (С.\\,Н.~Балыбин, Артём) '
        'с дополнениями, разложенный по заданиям · оптика — из вкладки «Оптика» тренажёра}\\par',
        '\\vspace{4pt}',
    ]
    for n, (p, subs) in enumerate(parts):
        if p['id'] == 'obshee':
            doc.append(HEAD)
            continue
        if p['id'] == 'n14':        # 14–15 — длинный блок: начинается сразу за хвостом №13, а не с новой страницы
            doc.append('\\Needspace{25\\baselineskip}\\bigskip')
        else:
            doc.append('\\clearpage')
        doc.append('\\markright{' + p['kicker'] + '}')
        doc.append('\\section*{' + p['kicker'] + ' · ' + p['title'] + '}')
        if p.get('check'):
            doc.append('\\begin{thin}\n\\small ' + p['check'] + '\n\\end{thin}')
        for num, head, got in subs:
            if head:
                doc.append('\\Needspace{6\\baselineskip}')
                doc.append('\\subsection*{' + (num + '\\quad ' if num else '') + head + '}')
            doc.append(tex_els(got))
    doc.append('\\end{document}')
    return '\n'.join(doc) + '\n'


def main():
    src = document()
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        shutil.copy(DIR / 'preamble.tex', t / 'preamble.tex')
        (t / 'zadaniya.tex').write_text(src, encoding='utf-8')
        for _ in range(2):
            r = subprocess.run(['xelatex', '-interaction=nonstopmode', 'zadaniya.tex'], cwd=t, capture_output=True, text=True)
        log = (t / 'zadaniya.log').read_text(encoding='utf-8', errors='replace')
        errs = [ln for ln in log.split('\n') if ln.startswith('!')]
        if errs or not (t / 'zadaniya.pdf').exists():
            print('\n'.join(errs[:20]) or r.stdout[-3000:])
            (DIR / 'zadaniya_debug.tex').write_text(src, encoding='utf-8')
            raise SystemExit('ошибка сборки, исходник: tools/fiz/zadaniya_debug.tex')
        pages = re.search(r'Output written on zadaniya\.pdf \((\d+) pages?', log).group(1)
        over = log.count('Overfull \\hbox')
        shutil.copy(t / 'zadaniya.pdf', OUT)
    print('написано', OUT, f'страниц {pages}', f'overfull {over}')


if __name__ == '__main__':
    main()
