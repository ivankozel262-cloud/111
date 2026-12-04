"""Собирает trainers/fiz-teoriya.html — теорию по физике к заданиям 11–15 для приложения.

Страница разложена по заданиям (с 04.12.2026): Общее · 11 · 12 · 13 · 14–15. Какой кусок конспекта куда идёт — PLAN ниже.
Каждый кусок (строка таблицы формул, пункт списка, абзац, рамка, таблица, рисунок) стоит ровно в одном месте:
сборка падает, если кусок потерян или повторён.

Источник — tools/fiz/konspekt.tex (+ preamble.tex): исходник PDF «Электродинамика — конспект» (9 стр.),
восстановленный 04.12.2026 из чата, где PDF собирался (05.11.2026), со всеми правками того чата,
включая дописки после сверки с демоверсией ФИПИ 2027. Текст страницы берётся из него без изменений.
Рисунки — tools/fiz/fig/NN.svg, собираются из tools/fiz/fig.tex скриптом tools/fiz/build_fig.sh.
Формулы переводятся в MathML через pandoc. Шрифт формул — DejaVu Math TeX Gyre (как в PDF), урезанный до нужных
знаков; если шрифта в системе нет, берётся уже урезанный tools/fiz/math.woff.

Оптика — tools/fiz/optika.tex: текст вкладки «Оптика» тренажёра (в конспекте оптики нет).

Поправить текст — в konspekt.tex или optika.tex, потом из корня репозитория:  python3 tools/fiz/build_theory.py
"""
import base64
import html as H
import io
import pathlib
import re
import subprocess
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[2]
DIR = ROOT / 'tools' / 'fiz'
SRC = DIR / 'konspekt.tex'
OPT = DIR / 'optika.tex'
OUT = ROOT / 'trainers' / 'fiz-teoriya.html'
SHELL = (DIR / 'theory_shell.html').read_text(encoding='utf-8')
FONT_SRC = pathlib.Path('/usr/share/fonts/truetype/dejavu/DejaVuMathTeXGyre.ttf')
FONT_WOFF = DIR / 'math.woff'

MUST = '<span class="mk" title="Выучить наизусть">■</span>'
DER = '<span class="mk" title="Формулы нет в кодификаторе: во 2 части вывести">◇</span>'

# Как показывать каждую таблицу. Ключ — кусок текста из первых двух строк, по которому таблица узнаётся.
#   keep      — обычная таблица (узкие, на телефоне помещаются)
#   stack     — на телефоне строка становится карточкой: заголовок строки, под ним столбцы с подписями
#   cap       — «что меняется у конденсатора»: две таблицы — «отключён» и «подключён»
#   transpose — строки и столбцы меняются местами (широкие таблицы из 2–4 строк)
# Таблица «Элементы цепи» (амперметр, вольтметр, …) разбирается по строкам: строки идут в разные задания.
TABLES = {
    'Величина': 'keep', 'Приставки': 'keep', 'Константы': 'keep', 'Где предмет': 'keep',
    'Источник': 'stack', 'Проводник': 'stack', 'Последовательно': 'stack', 'Электрическое поле': 'stack',
    'Правило': 'stack', 'Конденсатор': 'stack', 'Отключён': 'cap', 'Момент': 'transpose', 'Маятник': 'transpose',
}

N13 = ('\\textbf{Что проверяет №13} — одна из тем: колебательный контур (как меняются период и частота, период по графику, '
       'период изменения энергии, длина волны); плоское зеркало; собирающая линза (построение, $F$ и $D$). '
       'В сборнике Демидовой 2027 (30 вариантов) оптика — больше половины №13: зеркало в 9 вариантах (углы, повёрнутое '
       'зеркало, фигура на шахматной доске перед зеркалом), линза — в 8 (изображение точки по клеткам). '
       'Оптики в PDF-конспекте нет: зеркало и линза здесь — из вкладки «Оптика» тренажёра.')

# Что куда. Подраздел: (номер для оглавления или None, заголовок или None, [куски]).
# Кусок — отрывок его исходного текста (должен найтись ровно один раз), 'fig:NN' — рисунок, 'note:…' — строка-ссылка.
PLAN = [
    {'id': 'obshee', 'chip': 'Общее', 'subs': [
        (None, None, ['— выучить наизусть']),
        (None, 'Как устроена электродинамика (вся система на одной схеме)', ['fig:01', '\\textbf{Идея:}']),
        (None, 'Величины, единицы, приставки, константы', ['\\textbf{Величина}', 'Приставки}', 'Константы}']),
    ]},
    {'id': 'n11', 'chip': '11', 'kicker': 'Задание 11', 'title': 'Кулон, ток, цепи, мощность',
     'check': '\\textbf{Что проверяет №11} (ФИПИ; в 2027 без изменений): закон Кулона — сравнение сил; сила тока и заряд по графикам '
              '$q(t)$ и $I(t)$; закон Ома для участка цепи, сопротивление по ВАХ; работа и мощность тока, закон Джоуля–Ленца. '
              'В цепях бывают амперметр и вольтметр, иногда показания надо снять по фото прибора.',
     'subs': [
        ('11.1', 'Заряд и закон Кулона', ['& Закон сохранения заряда &', '& Одинаковые шарики соприкоснулись &',
                                         '& Закон Кулона &', '\\textbf{Два рода зарядов}']),
        ('11.2', 'Сила тока, закон Ома, сопротивление', ['$I=\\dfrac{\\Delta q}{\\Delta t}$', '& Закон Ома для участка цепи &',
                                                      '& Сопротивление проводника &', '\\textbf{Графики}: по $q(t)$',
                                                      '\\textbf{ВАХ}', '\\textbf{Идеальный источник}']),
        ('11.3', 'Соединения проводников', ['\\textbf{Последовательно}', 'Как упрощать схемы:', 'точки, соединённые проводом',
                                            '\\textbf{закорачивает}', 'диод в обратном направлении', 'не «съедает» ток',
                                            '\\textbf{Амперметр}', '\\textbf{Вольтметр}']),
        ('11.4', 'Работа, мощность, тепло', ['& Работа тока &', '& Закон Джоуля–Ленца &', '$P=\\dfrac{A}{t}',
                                             '«Количество теплоты в единицу времени»']),
    ]},
    {'id': 'n12', 'chip': '12', 'kicker': 'Задание 12', 'title': 'Магнитное поле, индукция, катушка',
     'check': '\\textbf{Что проверяет №12}: силы Ампера и Лоренца — простые расчёты; магнитный поток и закон Фарадея, '
              'в том числе по графикам $\\Phi(t)$ и $B(t)$; индуктивность, ЭДС самоиндукции, энергия катушки.',
     'subs': [
        ('12.1', 'Силы Ампера и Лоренца', ['& Сила Ампера (на проводник с током) &', '& Сила Лоренца (на движущийся заряд) &']),
        ('12.2', 'Магнитный поток и закон Фарадея', ['Явление ЭМИ:', '& Магнитный поток & $\\Phi=BS', '& Закон Фарадея &',
                                                     '& Индукционный ток &', '& Что именно меняется &', '& Вращение рамки &',
                                                     '\\textbf{По графику $\\Phi(t)$}']),
        ('12.3', 'Самоиндукция и катушка', ['& Индуктивность & $\\Phi=LI$', '& ЭДС самоиндукции &', '& Энергия магнитного поля катушки &',
                                            '\\textbf{Самоиндукция} — та же ЭМИ']),
    ]},
    {'id': 'n13', 'chip': '13', 'kicker': 'Задание 13', 'title': 'Колебательный контур и оптика', 'check': N13,
     'subs': [
        ('13.1', 'Колебательный контур', ['Конденсатор $C$ + катушка $L$', '& Формула Томсона &', '& Связи &',
                                          '& Длина электромагнитной волны &', 'fig:02', 'fig:03', 'От максимума до нуля',
                                          'Энергии $W_C$ и $W_L$', 'Аналогия с пружинным маятником', '$v=x\'$']),
        ('13.2', 'Плоское зеркало', ['Угол падения равен углу отражения', 'Если луч составляет с плоскостью зеркала',
                                     'Угол между падающим и отражённым', 'Изображение мнимое, прямое, того же размера',
                                     'Предмет отошёл от зеркала', 'Зеркало повернули на угол',
                                     'Зеркало сдвинули на $x$']),
        ('13.3', 'Тонкая линза', ['\\Gamma=\\dfrac Hh', 'расстояние от предмета до линзы', 'Оптическая сила в диоптриях',
                                  'Три удобных луча', 'Где предмет (собирающая)']),
    ]},
    {'id': 'n14', 'chip': '14–15', 'kicker': 'Задания 14–15', 'title': 'Утверждения и «как изменится» — всё остальное',
     'check': '\\textbf{№14} — выбрать верные утверждения по рисунку, графику или таблице: электризация, конденсатор, проводник '
              'и частица в магнитном поле, ЭМИ, колебания, оптика. \\textbf{№15} — «как изменятся величины» (цепи, частица '
              'в магнитном поле, конденсатор, контур, оптика) или соответствие графиков в контуре. Формулы из 11–13 нужны '
              'и здесь; ниже — только то, чего там нет. Значок § — параграф PDF-конспекта.',
     'subs': [
        ('§1', 'Заряды и поле', ['& Заряд дискретен &', '\\textbf{Электризация}', '\\textbf{Электрометр}',
                                 'Заряды действуют друг на друга \\textbf{через поле}', 'Напряжённость — силовая',
                                 'Потенциал — энергетическая', '& Напряжение &', '& Работа поля &', '& Однородное поле &',
                                 '& Принцип суперпозиции &', '\\textbf{Линии напряжённости:}', 'выходят из «$+$»',
                                 '\\textbf{по касательной}', 'потенциал убывает вдоль линии поля',
                                 '\\textbf{Поля разных тел:}', '\\textbf{Источник}']),
        ('§1.3', 'Заряд в однородном поле', ['$F=qE=\\text{const}$', 'Влетает перпендикулярно линиям',
                                           'Разгон/торможение вдоль линий', 'Равновесие пылинки/капли']),
        ('§1.4', 'Проводники и диэлектрики', ['\\textbf{Проводник}', 'Незаряженное тело в поле']),
        ('§2', 'Конденсатор', ['Две проводящие пластины', '& Электроёмкость & $C=', '& Плоский конденсатор &',
                               'Поле внутри & $E=\\dfrac{U}{d}$', '& Энергия &', '$C=C_1+C_2$', '\\dfrac1C=\\dfrac1{C_1}',
                               'ГЛАВНОЕ ПРАВИЛО', '\\textbf{Что меняется}', '\\textbf{Отключён} ($q$ = const)', 'Заземлённая пластина',
                               '\\textbf{Перетекание заряда}', 'Электрометр, подключённый к конденсатору', '«Во сколько раз»']),
        ('§3', 'Полная цепь и «как изменится»', ['note:Соединения проводников, упрощение схем, амперметр и вольтметр — в №11.',
                                                 '\\textbf{Ток есть}', '& ЭДС &', '& Закон Ома для полной цепи &',
                                                 '& Напряжение на клеммах', '& Короткое замыкание', '& Мощности &',
                                                 '& Максимум мощности', 'График $U(I)', 'Внешнее $R$ растёт',
                                                 'Обозначение ЭДС', '\\textbf{Реостат}', '\\textbf{Диод}',
                                                 '\\textbf{Конденсатор} & пока', '\\textbf{Катушка} (идеальная)',
                                                 'Алгоритм «как изменится»']),
        ('§4', 'Магнитное поле', ['note:Модули сил Ампера и Лоренца — в №12.', 'Создаётся & любыми зарядами',
                                  '\\textbf{всегда два полюса}', 'Магнитная стрелка', 'Однородное поле: между полюсами',
                                  'Поля складываются векторно', 'Правила рук}', '\\textbf{Правило}',
                                  '& Движение по окружности', '& Радиус &', '& Период и частота обращения &',
                                  '& Ускорение &', '& Скрещенные', '\\textbf{работы не совершает}', 'Траектория:',
                                  'Частицы: протон', 'Проводник на нитях']),
        ('§5', 'Электромагнитная индукция: правило Ленца', ['note:Магнитный поток и закон Фарадея — в №12.',
                                                            '& Проводник движется в поле &', 'Правило Ленца:}',
                                                            'Следствия Ленца', 'магнит \\textbf{вдвигают}',
                                                            'кольцо из диэлектрика', 'перемычку на рельсах',
                                                            'две катушки одна в другой']),
        ('§6', 'Катушка', ['Катушка — «инертность тока»', '\\textbf{замкнули}', '\\textbf{разомкнули}',
                           'лампа параллельно катушке', 'Конденсатор и катушка — двойники', 'Запасает энергию &']),
        ('§7', 'Колебательный контур', ['note:Формула Томсона, период по графику, период энергии $T/2$ — в №13.',
                                        '& Заряд, напряжение, ток &', '& Амплитуды &', '& Закон сохранения энергии &',
                                        'Один период по четвертям', '\\textbf{Момент}', '$q$ и $u$ меняются вместе',
                                        'fig:04', 'fig:05', '\\textbf{Модуль} ($|q|$', 'График «заряда конденсатора»']),
        ('Опт.', 'Преломление', ['note:В 30 вариантах сборника Демидовой 2027 оптики в 14–15 не было. По ФИПИ она здесь возможна (преломление — в №15), поэтому теория оставлена.',
                                        'n_1\\sin\\alpha=n_2\\sin\\beta', 'Углы падения $\\alpha$ и преломления',
                                        'частота не меняется', 'Показатель преломления — свойство вещества',
                                        'плоскопараллельной пластинки', 'Полное внутреннее отражение']),
        ('Опт.', 'Как меняется изображение в линзе', ['Предмет дальше фокуса', 'Предмет между фокусом и линзой',
                                                              'Линзу заменили на более сильную']),
    ]},
]


# ---------- разбор LaTeX ----------

def group(s, i):
    """s[i] == '{' → (содержимое, индекс после закрывающей скобки)."""
    assert s[i] == '{', s[i:i + 40]
    d, j = 0, i
    while j < len(s):
        c = s[j]
        if c == '\\':
            j += 2
            continue
        if c == '{':
            d += 1
        elif c == '}':
            d -= 1
            if d == 0:
                return s[i + 1:j], j + 1
        j += 1
    raise ValueError('нет закрывающей скобки: ' + s[i:i + 60])


def find_end(s, i, env):
    pat = re.compile(r'\\(begin|end)\{' + re.escape(env) + r'\}')
    d = 1
    for m in pat.finditer(s, i):
        d += 1 if m.group(1) == 'begin' else -1
        if d == 0:
            return m.start(), m.end()
    raise ValueError('нет \\end{' + env + '}')


def split_top(s, sep):
    """Делит строку по sep вне фигурных скобок и вне $…$."""
    out, buf, d, math, i = [], [], 0, False, 0
    word = sep[1:].isalpha() if sep.startswith('\\') else False
    while i < len(s):
        if d == 0 and not math and s.startswith(sep, i) and not (word and s[i + len(sep):i + len(sep) + 1].isalpha()):
            out.append(''.join(buf))
            buf = []
            i += len(sep)
            continue
        c = s[i]
        if c == '\\':
            buf.append(s[i:i + 2])
            i += 2
            continue
        if c == '$':
            math = not math
        elif c == '{':
            d += 1
        elif c == '}':
            d -= 1
        buf.append(c)
        i += 1
    out.append(''.join(buf))
    return out


def clean(s):
    s = '\n'.join(re.sub(r'(?<!\\)%.*', '', ln) for ln in s.split('\n'))
    n1 = len(re.findall(r'\\noindent\{\\renewcommand\{\\arraystretch\}', s))
    s = re.sub(r'\\noindent\{\\renewcommand\{\\arraystretch\}\{[\d.]+\}(\\small)?', '', s)
    n2 = s.count('\\end{tabularx}}')
    assert n1 == n2, (n1, n2)
    s = s.replace('\\end{tabularx}}', '\\end{tabularx}')
    s = re.sub(r'\\renewcommand\{\\arraystretch\}\{[\d.]+\}', '', s)
    s = re.sub(r'\\(Needspace|needspace|vspace)\{[^}]*\}', '', s)
    s = re.sub(r'\\(smallskip|noindent|hfill|RaggedRight|small)(?![A-Za-z])', '', s)
    return s


def key_breaks(s):
    """В рамке «\\\\» — перенос строки: делаем из него новый абзац (вне формул и вложенных окружений)."""
    parts = split_top(s, '\\\\')
    out = parts[0]
    for p in parts[1:]:
        out += '\n\n' + re.sub(r'^\[[^\]]*\]', '', p)
    return out


BEGIN = re.compile(r'\\begin\{(\w+)\}')
SECTION = re.compile(r'\\(section|subsection)(\*?)\{')


def parse_blocks(s, figs):
    out, buf = [], []

    def flush():
        t = ''.join(buf)
        buf.clear()
        for p in re.split(r'\n\s*\n|\\par(?![A-Za-z])', t):
            if p.strip():
                out.append({'t': 'p', 'tex': p.strip()})

    i = 0
    while i < len(s):
        m = SECTION.match(s, i)
        if m:
            flush()
            g, i = group(s, m.end() - 1)
            out.append({'t': m.group(1), 'num': not m.group(2), 'tex': g})
            continue
        m = BEGIN.match(s, i)
        if m:
            flush()
            env = m.group(1)
            a, (b, e) = m.end(), find_end(s, m.end(), m.group(1))
            inner = s[a:b]
            i = e
            if env == 'ft':
                rows = [split_top(r, '&') for r in split_top(inner, '\\rr')]
                assert all(len(r) == 4 for r in rows), rows
                out.append({'t': 'ft', 'rows': rows})
            elif env == 'key':
                out.append({'t': 'key', 'raw': inner, 'blocks': parse_blocks(key_breaks(inner), figs)})
            elif env in ('itemize', 'enumerate'):
                items = split_top(inner, '\\item')
                assert not items[0].strip()
                out.append({'t': 'ul' if env == 'itemize' else 'ol', 'items': [x.strip() for x in items[1:]]})
            elif env == 'tabularx':
                t = parse_table(inner)
                t['raw'] = inner                    # для PDF: таблица целиком, как в исходнике
                out.append(t)
            elif env == 'fl':
                out.append({'t': 'fl', 'tex': inner.strip()})
            elif env == 'center':
                assert '\\begin{tikzpicture}' in inner
                out.append({'t': 'fig', 'n': figs.pop(0), 'raw': inner})
            elif env == 'minipage':
                inner = re.sub(r'^\[\w\]\{[^}]*\}', '', inner)
                out.extend(parse_blocks(inner, figs))
            else:
                raise ValueError('неизвестное окружение: ' + env)
            continue
        c = s[i]
        if c == '$':
            j = s.index('$', i + 1)
            buf.append(s[i:j + 1])
            i = j + 1
            continue
        if c == '\\':
            buf.append(s[i:i + 2])
            i += 2
            continue
        buf.append(c)
        i += 1
    flush()
    return out


def parse_table(inner):
    _, j = group(inner, 0)                      # ширина
    if inner[j] == '[':
        j = inner.index(']', j) + 1
    _, j = group(inner, j)                      # столбцы
    head_raw, body = inner[:j], inner[j:]
    body = re.sub(r'\\(toprule|bottomrule)', '', body)
    body = re.sub(r'\\specialrule\{[^}]*\}\{[^}]*\}\{[^}]*\}', '', body)
    head_end = None
    rows = []
    for r in split_top(body, '\\\\'):
        if r.strip().startswith('\\midrule'):
            head_end = len(rows)
            r = r.strip()[len('\\midrule'):]
        if not r.strip():
            continue
        cells = []
        for c in split_top(r, '&'):
            c = c.strip()
            m = re.match(r'\\multicolumn\{(\d+)\}', c)
            if m:
                _, j = group(c, m.end())        # выравнивание
                g, _ = group(c, j)
                cells.append({'tex': g, 'span': int(m.group(1))})
            else:
                cells.append({'tex': c, 'span': 1})
        rows.append(cells)
    for k, r in enumerate(rows):
        for c in r:
            c['head'] = head_end is not None and k < head_end
    return {'t': 'table', 'rows': rows, 'nhead': head_end or 0, 'head_raw': head_raw}


# ---------- строка текста → HTML ----------

MATHS = []          # исходники формул, по порядку
ARRAY = re.compile(r'\$\\begin\{array\}\{@\{\}l@\{\}\}(.*?)\\end\{array\}\$', re.S)
MACROS = [(r'\FL', r'F_{\text{Л}}')]


def add_math(src):
    src = src.strip()
    for a, b in MACROS:
        src = src.replace(a, b)
    boxed = False
    m = re.fullmatch(r'\\boxed\{(.*)\}', src, re.S)
    if m:
        src, boxed = m.group(1), True
    MATHS.append(src)
    tag = f'\x00{len(MATHS) - 1}\x00'
    return f'<span class="boxed">{tag}</span>' if boxed else tag


def inline(t):
    t = t.strip()
    t = ARRAY.sub(lambda m: '<br>'.join('$' + r.strip() + '$' for r in re.split(r'\\\\(?:\[[^\]]*\])?', m.group(1))), t)
    t = re.sub(r'\\up(?![A-Za-z])', '↑', t)
    t = re.sub(r'\\dn(?![A-Za-z])', '↓', t)
    keep = {}

    def m_repl(m):
        k = f'\x01{len(keep)}\x01'
        keep[k] = add_math(m.group(1))
        return k
    t = re.sub(r'\$(.+?)\$', m_repl, t, flags=re.S)
    t = t.replace('<br>', '\x02')
    t = H.escape(t, quote=False).replace('\x02', '<br>')
    t = cmds(t)
    for k, v in keep.items():
        t = t.replace(k, v)
    return re.sub(r'[ \t\r\n]+', ' ', t).strip()     # \quad, \qquad, ~ — не схлопывать


def cmds(t):
    out, i = [], 0
    while i < len(t):
        c = t[i]
        if c == '\\':
            m = re.match(r'\\([A-Za-z]+)|\\(.)', t[i:])
            name, word = (m.group(1), True) if m.group(1) else (m.group(2), False)
            j = i + m.end()
            if word:
                while j < len(t) and t[j] == ' ':
                    j += 1
            if name in ('textbf', 'textit'):
                g, j = group(t, j)
                out.append(('<b>{}</b>' if name == 'textbf' else '<i>{}</i>').format(cmds(g)))
            elif name == 'must':
                out.append(MUST)
            elif name == 'der':
                out.append(DER)
            elif name == 'quad':
                out.append('\u2002')
            elif name == 'qquad':
                out.append('\u2003')
            elif name == ' ':
                out.append(' ')
            elif name == ',':
                out.append('\u202f')
            elif name == '\\':
                out.append('<br>')
                mm = re.match(r'\[[^\]]*\]', t[j:])
                if mm:
                    j += mm.end()
            elif name == 'ldots':
                out.append('…')
            else:
                raise ValueError('неизвестная команда \\' + name + ' в: ' + t[max(0, i - 40):i + 40])
            i = j
            continue
        if c == '~':
            out.append('\u00a0')
        elif c == '{':
            g, i = group(t, i)
            out.append(cmds(g))
            continue
        elif c == '}':
            raise ValueError('лишняя скобка: ' + t[max(0, i - 40):i + 40])
        else:
            out.append(c)
        i += 1
    return ''.join(out)


def plain(h):
    return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', '', h))).strip()


# ---------- блоки → HTML ----------

def render_ft(b):
    rows = []
    for mk, name, f, note in b['rows']:
        mk = inline(mk)
        name = inline(name)
        rows.append(f'<div class="fr u"><div class="fn">{(mk + " ") if mk else ""}{name}</div>'
                    f'<div class="ff">{inline(f)}</div>' + (f'<div class="fx">{inline(note)}</div>' if note.strip() else '') + '</div>')
    return '<div class="ftab">' + ''.join(rows) + '</div>'


def cells_html(r):
    return [{'h': inline(c['tex']), 'span': c['span'], 'tex': c['tex']} for c in r]


def short_label(c):
    """Подпись столбца на телефоне: жирная часть заголовка, если кроме неё есть пояснение в скобках."""
    m = re.match(r'\\textbf\{', c['tex'])
    if m:
        g, j = group(c['tex'], m.end() - 1)
        if c['tex'][j:].strip():
            return inline(g), True
    return c['h'], False


def render_keep(rows, nhead, extra_cls=''):
    out = [f'<div class="tbl keep{extra_cls}"><table>']
    head = rows[:nhead]
    body = rows[nhead:]
    ncol = max(sum(c['span'] for c in r) for r in rows)
    if len(head) == 1 and len(head[0]) == 1 and head[0][0]['span'] == ncol:
        out.append(f'<caption>{head[0][0]["h"]}</caption>')
        head = []
    if head:
        out.append('<thead>' + ''.join('<tr>' + ''.join(
            f'<th{" colspan=%d" % c["span"] if c["span"] > 1 else ""}>{c["h"]}</th>' for c in r) + '</tr>' for r in head) + '</thead>')
    out.append('<tbody>')
    for r in body:
        out.append('<tr class="u">' + ''.join(
            f'<td{" colspan=%d" % c["span"] if c["span"] > 1 else ""}>{c["h"] or "—"}</td>' for c in r) + '</tr>')
    out.append('</tbody></table></div>')
    return ''.join(out)


def render_stack(rows, nhead):
    head = rows[0] if nhead else None
    body = rows[nhead:]
    labels, legend = [], False
    if head:
        for c in head:
            lab, extra = short_label(c)
            labels.append(lab)
            legend = legend or extra
    cls = 'tbl stack titled' + (' legend' if legend else '')
    out = [f'<div class="{cls}"><table>']
    if head:
        out.append('<thead><tr>' + ''.join(f'<th>{c["h"]}</th>' for c in head) + '</tr></thead>')
    out.append('<tbody>')
    for r in body:
        tds = []
        for j, c in enumerate(r):
            lab = f'<span class="cl">{labels[j]}</span>' if head and j > 0 and labels[j] else ''
            tds.append(f'<td>{lab}{c["h"] or "—"}</td>')
        out.append('<tr class="u">' + ''.join(tds) + '</tr>')
    out.append('</tbody></table></div>')
    return ''.join(out)


def render_cap(rows, nhead):
    """«Что меняется» у конденсатора: в PDF одна таблица на 9 столбцов, здесь две — отключён и подключён."""
    top, sub, body = rows[0], rows[1], rows[nhead:]
    assert nhead == 2 and [c['span'] for c in top] == [1, 4, 4] and len(sub) == 9
    out = ['<div class="cap">']
    for k, (a, b) in enumerate(((1, 5), (5, 9))):
        cap = top[k + 1]['h']
        th = ''.join(f'<th>{c["h"]}</th>' for c in [sub[0]] + sub[a:b])
        trs = ''.join('<tr class="u">' + ''.join(
            f'<td>{c["h"]}</td>' for c in [r[0]] + r[a:b]) + '</tr>' for r in body)
        out.append(f'<div class="tbl keep arrows"><table><caption>{cap}</caption><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')
    out.append('</div>')
    return ''.join(out)


def render_transpose(rows, nhead):
    assert all(c['span'] == 1 for r in rows for c in r)
    n = len(rows[0])
    assert all(len(r) == n for r in rows)
    note = lambda h: re.sub(r'\(([^()<>]+)\)', r'<span class="nt">(\1)</span>', h)   # «(перезарядился)» — мельче, чтобы влезло в экран
    t = [[{'h': note(rows[i][j]['h']), 'span': 1} for i in range(len(rows))] for j in range(n)]
    return render_keep(t, 1, ' tr')


def render_table(b):
    rows = [cells_html(r) for r in b['rows']]
    first = plain(' '.join(c['h'] for c in rows[0] + (rows[1] if len(rows) > 1 else [])))
    modes = [m for sig, m in TABLES.items() if sig in first]
    assert len(modes) == 1, (first, modes)
    mode = modes[0]
    if mode == 'keep':
        return render_keep(rows, b['nhead'])
    if mode == 'stack':
        return render_stack(rows, b['nhead'])
    if mode == 'cap':
        return render_cap(rows, b['nhead'])
    return render_transpose(rows, b['nhead'])


def svg(name, label):
    s = (DIR / 'fig' / f'{name}.svg').read_text(encoding='utf-8')
    s = re.sub(r'<\?xml[^>]*>\s*', '', s)
    s = s.replace('rgb(0%, 0%, 0%)', 'currentColor').replace('rgb(50%, 50%, 50%)', '#8e8e93')
    p = 'f' + name
    s = re.sub(r'id="([^"]+)"', lambda m: f'id="{p}-{m.group(1)}"', s)
    s = re.sub(r'(xlink:href|href)="#([^"]+)"', lambda m: f'{m.group(1)}="#{p}-{m.group(2)}"', s)
    s = re.sub(r'url\(#([^)]+)\)', lambda m: f'url(#{p}-{m.group(1)})', s)
    s = re.sub(r'(\d+\.\d\d)\d+', r'\1', s)
    s = re.sub(r'<svg ([^>]*?) width="[\d.]+" height="[\d.]+"', r'<svg \1 role="img" aria-label="' + H.escape(label) + '"', s, count=1)
    return re.sub(r'>\s+<', '><', s).strip()


FIGS = {
    '01': 'Схема раздела: заряды → поле → ток → магнитное поле → ЭМИ → самоиндукция; конденсатор и катушка → LC-контур',
    '02': 'График q(t)', '03': 'График i(t)', '04': 'График энергии конденсатора W_C(t)',
    '05': 'График модуля напряжения |u|(t)',
}


def p_html(tex):
    h = inline(tex)
    lead = tex.startswith('\\textbf{') and plain(h).endswith(':')
    return f'<p class="u{" lead" if lead else ""}">{h}</p>'


def render(blocks):
    """Содержимое рамки."""
    out = []
    for b in blocks:
        t = b['t']
        if t == 'p':
            out.append(p_html(b['tex']))
        elif t in ('ul', 'ol'):
            out.append(f'<{t}>' + ''.join(f'<li class="u">{inline(x)}</li>' for x in b['items']) + f'</{t}>')
        else:
            raise ValueError('неожиданный блок в рамке: ' + t)
    return ''.join(out)


def flatten(blocks):
    """Блоки разбора → куски, которые раскладываются по заданиям."""
    els = []
    for b in blocks:
        t = b['t']
        if t in ('section', 'subsection'):
            continue
        if t == 'p':
            els.append({'k': 'p', 'tex': b['tex']})
        elif t in ('ul', 'ol'):
            els += [{'k': 'li', 'list': t, 'tex': x} for x in b['items']]
        elif t == 'ft':
            els += [{'k': 'fr', 'row': r, 'tex': ' & '.join(c.strip() for c in r)} for r in b['rows']]
        elif t == 'key':
            els.append({'k': 'key', 'b': b, 'tex': b['raw']})
        elif t == 'table':
            if '\\textbf{Амперметр}' in b['rows'][0][0]['tex']:      # «Элементы цепи»: строки независимы
                els += [{'k': 'trow', 'row': r, 'tex': ' & '.join(c['tex'] for c in r), 'head_raw': b['head_raw']}
                        for r in b['rows']]
            else:
                els.append({'k': 'table', 'b': b, 'tex': ' & '.join(c['tex'] for r in b['rows'] for c in r)})
        elif t == 'fig':
            els += [{'k': 'fig', 'n': n, 'tex': 'fig:' + n, 'raw': b['raw'], 'all': b['n']} for n in b['n']]
        elif t == 'fl':
            els.append({'k': 'fl', 'tex': b['tex']})
        else:
            raise ValueError('неожиданный блок ' + t)
    return els


def render_els(els):
    """Куски одного подраздела → HTML; соседние строки формул, пункты, строки таблицы и графики склеиваются."""
    out, i = [], 0
    while i < len(els):
        e, k, j = els[i], els[i]['k'], i + 1
        if k in ('fr', 'li', 'trow', 'fig'):
            while j < len(els) and els[j]['k'] == k and (k != 'li' or els[j]['list'] == e['list']) \
                    and (k != 'fig' or '01' not in (e['n'], els[j]['n'])):
                j += 1
        grp = els[i:j]
        if k == 'p':
            out.append(p_html(e['tex']))
        elif k == 'note':
            out.append(f'<p class="u note">{inline(e["tex"])}</p>')
        elif k == 'fl':
            out.append(f'<p class="u fl">{inline(e["tex"])}</p>')
        elif k == 'li':
            out.append(f'<{e["list"]}>' + ''.join(f'<li class="u">{inline(x["tex"])}</li>' for x in grp) + f'</{e["list"]}>')
        elif k == 'fr':
            out.append(render_ft({'rows': [x['row'] for x in grp]}))
        elif k == 'key':
            out.append('<section class="box">' + render(e['b']['blocks']) + '</section>')
        elif k == 'table':
            out.append(render_table(e['b']))
        elif k == 'trow':
            out.append(render_stack([cells_html(x['row']) for x in grp], 0))
        elif k == 'fig':
            cls = 'scheme' if e['n'] == '01' else 'plots'
            out.append(f'<figure class="fig {cls}">' + ''.join(svg(x['n'], FIGS[x['n']]) for x in grp) + '</figure>')
        i = j
    return ''.join(out)


# ---------- формулы: LaTeX → MathML (pandoc) ----------

def to_mathml(srcs):
    doc = ''.join(f'M{k}: ${s}$\n\n' for k, s in enumerate(srcs))
    r = subprocess.run(['pandoc', '-f', 'latex', '-t', 'html', '--mathml', '--wrap=none'],
                       input=doc, capture_output=True, text=True, check=True)
    if r.stderr.strip():
        raise SystemExit('pandoc: ' + r.stderr)
    found = dict((int(a), b) for a, b in re.findall(r'<p>M(\d+): (<math.*?</math>)</p>', r.stdout, re.S))
    assert len(found) == len(srcs), (len(found), len(srcs))
    out = []
    for k in range(len(srcs)):
        m = found[k]
        m = re.sub(r'<annotation[^>]*>.*?</annotation>', '', m, flags=re.S)
        m = m.replace('<semantics>', '').replace('</semantics>', '')
        m = m.replace(' xmlns="http://www.w3.org/1998/Math/MathML"', '')
        m = re.sub(r'<mn>(\d+)</mn><mo>,</mo><mn>(\d+)</mn>', r'<mn>\1,\2</mn>', m)   # 1{,}6 — десятичная запятая
        out.append(tune(m))
    return out


def tune(m):
    """Поправки к MathML от pandoc, чтобы формулы выглядели как в PDF:
    — стрелка вектора обычного размера, а не растянутая на всю букву;
    — скобки и модули растягиваются только вокруг дробей (как \\left( … \\right) в исходнике);
    — одиночный «+» или «−» (например «$+$» — положительный заряд) без пробелов вокруг."""
    root = ET.fromstring(m)
    parent = {c: p for p in root.iter() for c in p}
    for mo in root.iter('mo'):
        if mo.text == '→' and mo.get('accent') == 'true':
            mo.set('stretchy', 'false')
        elif mo.get('stretchy') == 'true' and mo.get('form') in ('prefix', 'postfix'):
            if parent[mo].find('.//mfrac') is None:
                mo.set('stretchy', 'false')
    # cos, sin, max — имена функций: прямым шрифтом и без пробелов оператора; после cos и sin — тонкий пробел, как в TeX
    for par in list(root.iter()):
        kids = list(par)
        for k in range(len(kids) - 1, -1, -1):
            mo = kids[k]
            if mo.tag == 'mo' and mo.text in ('cos', 'sin', 'max'):
                mo.tag = 'mi'
                mo.attrib.clear()
                if mo.text != 'max' and par.tag in ('mrow', 'math'):
                    if k + 1 < len(kids) and not (kids[k + 1].tag == 'mo' and kids[k + 1].get('form') == 'postfix'):
                        par.insert(k + 1, ET.Element('mspace', {'width': '0.1667em'}))
                    if k > 0 and kids[k - 1].tag not in ('mo', 'mspace'):
                        par.insert(k, ET.Element('mspace', {'width': '0.1667em'}))
    kids = list(root)
    if len(kids) == 1 and kids[0].tag == 'mo':
        kids[0].set('lspace', '0')
        kids[0].set('rspace', '0')
    return ET.tostring(root, encoding='unicode', short_empty_elements=False)


def math_font(mathml):
    chars = set(plain(' '.join(mathml)))
    chars |= set('0123456789+−=()[]{}|‖,./·⋅′√→')   # √ и растягиваемые знаки рисуются из шрифта, в тексте их нет
    if FONT_SRC.exists():
        from fontTools import subset
        from fontTools.ttLib import TTFont
        opt = subset.Options()
        opt.layout_features = ['*']
        opt.flavor = 'woff'
        opt.name_IDs = ['*']
        opt.notdef_outline = True
        f = TTFont(str(FONT_SRC), recalcTimestamp=False)   # без отметки времени: шрифт не меняется от сборки к сборке
        sub = subset.Subsetter(opt)
        sub.populate(unicodes=[ord(c) for c in chars])
        sub.subset(f)
        assert 'MATH' in f, 'в урезанном шрифте пропала таблица MATH'
        buf = io.BytesIO()
        f.flavor = 'woff'
        f.save(buf)
        FONT_WOFF.write_bytes(buf.getvalue())
    else:
        print('нет', FONT_SRC, '— беру готовый', FONT_WOFF.name)
    return base64.b64encode(FONT_WOFF.read_bytes()).decode()


# ---------- сборка ----------

def layout():
    """Разбор исходников и раскладка по PLAN: (заголовок в TeX, [(часть, [(номер, заголовок, [куски])])]).
    Падает, если кусок найден не один раз, потерян или повторён. Общая для страницы и для PDF (build_pdf.py)."""
    tex = SRC.read_text(encoding='utf-8')
    body = tex[tex.index('\\begin{document}') + len('\\begin{document}'):tex.index('\\end{document}')]
    body = clean(body)
    m = re.search(r'\{\\sffamily\\bfseries\\LARGE (.*?)\}\\par.*?\{\\sffamily (.*?)\}\\par', body, re.S)
    body = body[m.end():]
    els = flatten(parse_blocks(body, [['01'], ['02', '03', '04', '05']]))
    els += flatten(parse_blocks(clean(OPT.read_text(encoding='utf-8')), []))
    used = [0] * len(els)
    parts = []
    for p in PLAN:
        subs = []
        for num, head, sels in p['subs']:
            got = []
            for sel in sels:
                if sel.startswith('note:'):
                    got.append({'k': 'note', 'tex': sel[5:]})
                    continue
                hits = [k for k, e in enumerate(els) if sel in e['tex']]
                assert len(hits) == 1, ('кусок найден не один раз', sel, len(hits))
                used[hits[0]] += 1
                got.append(els[hits[0]])
            subs.append((num, head, got))
        parts.append((p, subs))
    lost = [e['tex'][:70] for e, u in zip(els, used) if u == 0]
    twice = [e['tex'][:70] for e, u in zip(els, used) if u > 1]
    assert not lost and not twice, ('потеряно', lost, 'дважды', twice)
    return m.group(1), parts, len(els)


def build():
    title_tex, layout_parts, nels = layout()
    title = inline(title_tex)
    parts = []
    for p, subs in layout_parts:
        chunks, toc, check = [], [], ''
        if p.get('check'):
            check = f'<section class="box check"><p class="u">{inline(p["check"])}</p></section>'
        for n, (num, head, got) in enumerate(subs):
            if head:
                sid = f'{p["id"]}-{n}'
                h = inline(head)
                if num:
                    toc.append(f'<a href="#{sid}"><span class="num">{num}</span>{h}</a>')
                    chunks.append(f'<h3 class="sec" id="{sid}"><span class="num">{num}</span><span>{h}</span></h3>')
                else:
                    chunks.append(f'<h3 class="sec" id="{sid}"><span>{h}</span></h3>')
            chunks.append(render_els(got))
        tochtml = ('<nav class="toc">' + ''.join(toc) + '</nav>') if toc else ''
        if p['id'] == 'obshee':
            head = ('<header class="head"><div class="kicker">Физика · задания 11–15</div>'
                    f'<h1>{title}</h1><div class="meta">Теория по заданиям: конспект по 12-часовому вебинару Профиматики '
                    '(С.\u202fН.\u00a0Балыбин, Артём) с дополнениями; оптика — из вкладки «Оптика» тренажёра</div></header>')
        else:
            head = f'<header class="th"><div class="kicker">{p["kicker"]}</div><h2>{inline(p["title"])}</h2></header>'
        parts.append(f'<section class="part" id="{p["id"]}" data-s="{p["id"]}">{head}<div class="card">{check}{tochtml}{"".join(chunks)}</div></section>')

    page_body = '\n'.join(parts)
    mathml = to_mathml(MATHS)
    for k, m in enumerate(mathml):
        page_body = page_body.replace(f'\x00{k}\x00', m)
    assert '\x00' not in page_body and '\x01' not in page_body
    chips = ''.join(f'<a class="chip" href="#{p["id"]}" data-s="{p["id"]}">{p["chip"]}</a>' for p in PLAN)
    page = (SHELL.replace('__FONT__', math_font(mathml))
            .replace('__CHIPS__', chips).replace('__BODY__', page_body))
    OUT.write_text(page, encoding='utf-8')
    print('написано', OUT.relative_to(ROOT), f'{len(page.encode()) // 1024} КБ', f'формул {len(MATHS)}',
          f'кусков {nels}', f'частей {len(parts)}')


if __name__ == '__main__':
    build()
