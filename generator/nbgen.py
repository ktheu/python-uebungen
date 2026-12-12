"""Erzeugt ein Übungsnotebook mit aufklappbaren Lösungen.

Ein Generator-Skript (z. B. gen_listen.py) beschreibt mit sec(), expl(), task() und predict()
die Abschnitte, Erklärungen und Aufgaben und ruft am Ende generate() auf.
Dabei werden alle Beispiele und Musterlösungen ausgeführt. Die erwarteten Ausgaben in den
Aufgaben stammen aus diesen Läufen. Geschrieben wird nur, wenn alles fehlerfrei läuft.
Zeichnet eine Musterlösung matplotlib-Diagramme, werden sie als PNG an die Aufgabenzelle angehängt
und als erwartete Ausgabe angezeigt (siehe run_mit_bildern()).

Das Notebook landet in ../content/ (neben dem Ordner generator/), mit generate(..., ordner='extern') in ../extern/,
oder im als Argument angegebenen Ordner.
"""
import base64
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile

sys.stdout.reconfigure(encoding='utf-8')

sections = []
setup_cell = None

# Sprache des Notebooks, gesetzt von generate(..., sprache=...): Kernel, Platzhalter in den Aufgabenzellen,
# Sprache der Codeblöcke in Markdown. Bei 'python' werden erwartete Ausgaben als Codeblock gezeigt,
# sonst liefert die Ausführungsfunktion fertiges Markdown (z. B. eine Tabelle bei SQL).
SPRACHEN = {
    'python': {
        'kernelspec': {'display_name': 'Python 3 (ipykernel)', 'language': 'python', 'name': 'python3'},
        'language_info': {'codemirror_mode': {'name': 'ipython', 'version': 3}, 'file_extension': '.py',
                          'mimetype': 'text/x-python', 'name': 'python', 'nbconvert_exporter': 'python',
                          'pygments_lexer': 'ipython3', 'version': '3.12.8'},
        'platzhalter': '# your code',
        'codeblock': 'python'},
    'sqlite': {
        'kernelspec': {'display_name': 'SQLite (xsqlite)', 'language': 'sqlite', 'name': 'xsqlite'},
        'language_info': {'name': 'sqlite'},
        'platzhalter': '',  # leere Zelle: wird nicht ausgeführt (eine Zelle nur mit Kommentar gibt im Kernel einen Fehler)
        'codeblock': 'sql'},
    # Arbeitsblätter, deren Code in einem anderen Programm läuft (MiniZinc IDE): Code in Codezellen, die man nicht ausführt,
    # Ausgaben als Markdown darunter; unter jeder Aufgabe eine Codezelle für die eigene Lösung, Lösungen als Markdown-Block (mznnb.py).
    'minizinc': {
        'kernelspec': {'display_name': 'Python 3 (ipykernel)', 'language': 'python', 'name': 'python3'},
        'language_info': {'name': 'python'},
        'platzhalter': '% deine Lösung (ausführen in der MiniZinc IDE)',
        'codeblock': 'minizinc',
        'ohne_codezellen': True,
        'hinweis': '''Unter den Aufgaben kannst du jeweils die Lösung aufklappen. Versuche es aber immer zuerst selbst in der MiniZinc IDE!
Bei den Aufgaben „Was wird ausgegeben?“ überlegst du zuerst, führst dann das Modell in der IDE aus und vergleichst.
Die aufklappbare Lösung erklärt dort, wie die Ausgabe zustande kommt.'''},
}
code_als_markdown = None  # nur bei 'ohne_codezellen': Funktion code -> Markdown (z. B. Modell und Daten als zwei Blöcke)
code_als_zellen = None  # nur bei 'ohne_codezellen': Funktion code -> Liste von ('code'|'md', text), z. B. Modell, Überschrift, Daten
aktuelle_sprache = 'python'
ausfuehrung = None  # Funktion code -> (ausgabe, fehler, bilder); None bedeutet run_mit_bildern
ausgabe_markdown = False  # True: die Ausführungsfunktion liefert fertiges Markdown (pandas: Text in Codeblöcken, DataFrames als HTML)


def setup(md, code):
    """Zelle, die am Anfang beider Notebooks steht (z. B. zum Anlegen von Beispieldateien).
    Sie wird vor allen Aufgaben ausgeführt; alles läuft dabei in einem temporären Ordner."""
    global setup_cell
    setup_cell = {'md': md, 'code': code}


def sec(title, intro=None):
    sections.append({'title': title, 'intro': intro, 'items': []})


def expl(md, code, anhaenge=None, error=None):
    """anhaenge: {name: PNG-Daten}, im Markdown als ![...](attachment:name) eingebunden (z. B. ER-Diagramme).
    error: Fehlertyp, mit dem das Beispiel absichtlich endet (z. B. ValueError), sonst muss es fehlerfrei laufen.
    code=None: nur eine Markdown-Zelle (z. B. ein Diagramm zum Beispiel davor)."""
    sections[-1]['items'].append({'type': 'expl', 'md': md, 'code': code, 'anhaenge': anhaenge or {}, 'error': error})


def task(text, given='', solution='', kind='normal', error=None, anhaenge=None, erklaerung=None, zelle=None):
    """kind: 'normal' (mit erwarteter Ausgabe), 'free' (ohne erwartete Ausgabe), 'predict'.
    anhaenge: {name: PNG-Daten} für Bilder im Aufgabentext (![...](attachment:name)).
    erklaerung: nur bei 'predict', siehe predict().
    zelle: Code, der so in der Codezelle steht und verändert werden soll (z. B. fehlerhafter Code zum Verbessern).
    Statt given; die Lösung muss dann nicht damit beginnen. zelle muss fehlerfrei laufen."""
    sections[-1]['items'].append({'type': 'task', 'text': text, 'given': given.strip('\n'),
                                  'solution': solution.strip('\n'), 'kind': kind, 'error': error,
                                  'anhaenge': anhaenge or {}, 'erklaerung': erklaerung,
                                  'zelle': zelle.strip('\n') if zelle else None})


def predict(code, error=None, anhaenge=None, text='', erklaerung=None):
    """text: steht vor der Frage (z. B. ein Diagramm der beteiligten Tabellen).
    erklaerung: Markdown. Dann steht unter der Zelle eine aufklappbare Lösung mit der Ausgabe
    (bzw. dem Fehlertyp) und dieser Erklärung."""
    task(text + 'Was wird ausgegeben? Überlege zuerst, was ausgegeben wird. Führe dann die Zelle aus und vergleiche.',
         given=code, solution=code, kind='predict', error=error, anhaenge=anhaenge, erklaerung=erklaerung)


# ---------------------------------------------------------------- run solutions
def run(code):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            exec(code, {})
            err = None
        except Exception as e:  # noqa
            err = e
    return buf.getvalue(), err


BILD_DPI = 72  # Auflösung der erwarteten Diagramme (klein halten, die Bilder stehen im Notebook)


def run_mit_bildern(code):
    """Wie run(), sammelt aber zusätzlich alle matplotlib-Diagramme als PNG-Daten ein.
    matplotlib wird nur angefasst, wenn der Code es verwendet."""
    plt = None
    if 'matplotlib' in code:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        plt.close('all')
        matplotlib.rcdefaults()  # Stiländerungen einer Zelle sollen nicht in die nächste durchschlagen
        plt.show = lambda *args, **kwargs: None  # im Notebook zeigt plt.show() das Bild, hier wird es danach eingesammelt
    out, err = run(code)
    bilder = []
    if plt is not None:
        for nr in plt.get_fignums():
            buf = io.BytesIO()
            plt.figure(nr).savefig(buf, format='png', dpi=BILD_DPI, bbox_inches='tight', metadata={'Software': None})
            bilder.append(buf.getvalue())
        plt.close('all')
    return out, err, bilder


beilagen = []  # absolute Pfade der Dateien, die das Notebook öffnet (generate(..., dateien=...)); liegen neben dem Notebook


def check():
    alt = os.getcwd()
    tmp = tempfile.mkdtemp()
    for pfad in beilagen:  # wie in JupyterLite: die Dateien liegen im Ordner des Notebooks
        shutil.copy(pfad, tmp)
    os.chdir(tmp)
    try:
        return _check()
    finally:
        os.chdir(alt)
        shutil.rmtree(tmp)


def _check():
    problems = 0
    ausf = ausfuehrung or run_mit_bildern  # bei SQL usw. die eigene Ausführungsfunktion
    if setup_cell:
        out, err, bilder = ausf(setup_cell['code'])
        if err:
            print('SETUP ERROR', err); problems += 1
    for s_i, s in enumerate(sections, 1):
        n = 0
        for it in s['items']:
            if it['type'] == 'expl':
                if it['code'] is None:
                    continue
                out, err, bilder = ausf(it['code'])
                it['out'] = out  # nur bei Notebooks ohne Codezellen sichtbar (Ausgabe unter dem Beispiel)
                if it.get('error'):
                    if not isinstance(err, it['error']):
                        print('EXPL: EXPECTED ERROR MISSING', s['title']); problems += 1
                elif err:
                    print('EXPL ERROR', s['title'], err); problems += 1
                continue
            n += 1
            it['nr'] = f'{s_i}.{n}'
            out, err, it['bilder'] = ausf(it['solution'])
            if it['error']:
                if not isinstance(err, it['error']):
                    print('EXPECTED ERROR MISSING', it['nr']); problems += 1
            elif err:
                print('ERROR', it['nr'], err); problems += 1
            if it['given'] and not it['solution'].startswith(it['given']):
                print('GIVEN MISMATCH', it['nr']); problems += 1
            if it['zelle']:
                if it['given']:
                    print('ZELLE UND GIVEN', it['nr']); problems += 1
                if ausf(it['zelle'])[1]:
                    print('ZELLE ERROR', it['nr']); problems += 1
            it['out'] = out
            print(f'--- {it["nr"]} ({it["kind"]})\n{out}', end='')
            for b in it['bilder']:
                print(f'[Bild, {len(b) // 1024} KB]')
    print('PROBLEMS:', problems)
    return problems


# ---------------------------------------------------------------- notebooks
def md(src):
    return {'cell_type': 'markdown', 'metadata': {}, 'source': src}


def code(src):
    return {'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': src}


def bild_art(daten):
    """Dateiendung und MIME-Typ eines Bilds: JPEG (z. B. verkleinerte Fotos aus pandasnb.pillow_anhang), sonst PNG."""
    return ('jpg', 'image/jpeg') if daten[:2] == b'\xff\xd8' else ('png', 'image/png')


def bild_name(it, k):
    return f'aufgabe-{it["nr"]}-{k}.{bild_art(it["bilder"][k - 1])[0]}'


def task_md(it):
    text = f'#### Aufgabe {it["nr"]}\n\n' + it['text']  # bei 'predict' steht der Code nur in der Codezelle
    if it['kind'] == 'normal' and (aktuelle_sprache != 'python' or ausgabe_markdown):
        text += '\n\n**Erwartete Ausgabe:**\n\n' + it['out'].rstrip()
        for k in range(len(it.get('bilder', []))):
            text += f'\n\n![Erwartete Ausgabe](attachment:{bild_name(it, k + 1)})'
    elif it['kind'] == 'normal':
        text += '\n\n**Erwartete Ausgabe:**'
        if it['out'].strip() or not it['bilder']:
            text += f'\n```\n{it["out"].rstrip()}\n```'
        for k in range(len(it['bilder'])):  # Diagramme stehen als Anhang (attachment) in der Markdown-Zelle
            text += f'\n\n![Erwartete Ausgabe](attachment:{bild_name(it, k + 1)})'
    return text


def bilder_anhang(it):
    return {bild_name(it, k + 1): {bild_art(b)[1]: base64.b64encode(b).decode('ascii')}
            for k, b in enumerate(it['bilder'])}


def png_anhang(anhaenge):
    return {name: {'image/png': base64.b64encode(b).decode('ascii')} for name, b in anhaenge.items()}


def vorhersage_md(it):
    """Aufklappbare Lösung einer Vorhersage-Aufgabe: Ausgabe (bzw. Fehlertyp) und Erklärung."""
    text = '<details>\n<summary>Lösung anzeigen (erst selbst überlegen!)</summary>\n\n'
    if it['out'].strip():
        if aktuelle_sprache != 'python' or ausgabe_markdown:
            text += '**Ausgabe:**\n\n' + it['out'].rstrip() + '\n\n'
        else:
            text += f'**Ausgabe:**\n```\n{it["out"].rstrip()}\n```\n\n'
    if it['error']:
        text += f'**Fehler:** `{it["error"].__name__}`\n\n'
    return text + it['erklaerung'].strip() + '\n\n</details>'


def code_md(src):
    """Code als Markdown-Block (bei Notebooks ohne Codezellen über code_als_markdown, z. B. Modell und Daten getrennt)."""
    if code_als_markdown:
        return code_als_markdown(src)
    return f'```{SPRACHEN[aktuelle_sprache]["codeblock"]}\n{src}\n```'


def loesung_md(it):
    """Aufklappbare Lösung unter der Codezelle (Vorhersage-Aufgaben: vorhersage_md())."""
    titel = 'Beispiellösung anzeigen' if it['kind'] == 'free' else 'Lösung anzeigen'
    return (f'<details>\n<summary>{titel} (erst selbst probieren!)</summary>\n\n'
            f'{code_md(it["solution"])}\n\n</details>')


AUFKLAPP_HINWEIS = '''Unter den Aufgaben kannst du jeweils die Lösung aufklappen. Versuche es aber immer zuerst selbst!
Bei den Aufgaben „Was wird ausgegeben?“ gibt es keine Lösung zum Aufklappen: Dort führst du einfach die Zelle aus und vergleichst.'''
AUFKLAPP_HINWEIS_ERKLAERT = '''Unter den Aufgaben kannst du jeweils die Lösung aufklappen. Versuche es aber immer zuerst selbst!
Bei den Aufgaben „Was wird ausgegeben?“ überlegst du zuerst, führst dann die Zelle aus und vergleichst.
Die aufklappbare Lösung erklärt dort, wie die Ausgabe zustande kommt.'''


def code_zellen(src):
    """Code als (nicht ausführbare) Codezellen, bei Bedarf mit Markdown dazwischen (z. B. 'Daten (Datei ...):')."""
    teile = code_als_zellen(src) if code_als_zellen else [('code', src)]
    return [code(text) if art == 'code' else md(text) for art, text in teile]


def zellen_ohne_code(it, aufklappbar):
    """Zellen eines Beispiels oder einer Aufgabe in einem Arbeitsblatt, dessen Code in einem anderen Programm läuft
    (z. B. MiniZinc): Der Code steht in Codezellen, die man nicht ausführt; Ausgaben stehen als Markdown darunter."""
    if it['type'] == 'expl':
        zelle = md(it['md'])
        if it['anhaenge']:
            zelle['attachments'] = png_anhang(it['anhaenge'])
        zellen = [zelle]
        if it['code'] is not None:
            zellen += code_zellen(it['code'])
            if it.get('out', '').strip():
                zellen.append(md('**Ausgabe:**\n\n' + it['out'].rstrip()))
        return zellen
    if it['kind'] == 'predict':
        text = f'#### Aufgabe {it["nr"]}\n\n{it["text"]}'
    else:
        text = task_md(it)
    zelle = md(text)
    if it['anhaenge'] or (it['kind'] == 'normal' and it['bilder']):
        zelle['attachments'] = png_anhang(it['anhaenge'])
        if it['kind'] == 'normal':
            zelle['attachments'].update(bilder_anhang(it))
    zellen = [zelle]
    if it['kind'] == 'predict':
        zellen += code_zellen(it['solution'])
    else:
        # Zelle für die eigene Lösung (wird nicht ausgeführt, nur zum Aufschreiben und Nachlesen)
        platzhalter = SPRACHEN[aktuelle_sprache]['platzhalter']
        zellen.append(code(it['given'] + '\n' + platzhalter if it['given'] else platzhalter))
    if aufklappbar and it['kind'] != 'predict':
        zellen.append(md(loesung_md(it)))
    elif aufklappbar and it['erklaerung']:
        zellen.append(md(vorhersage_md(it)))
    return zellen


def build(titel, intro, loesung, aufklappbar):
    cells = []
    if loesung:
        cells.append(md(f'### {titel} - Lösungen'))
    elif aufklappbar:
        vorhersagen = [it for s in sections for it in s['items'] if it['type'] == 'task' and it['kind'] == 'predict']
        alle_erklaert = vorhersagen and all(it['erklaerung'] for it in vorhersagen)
        hinweis = AUFKLAPP_HINWEIS_ERKLAERT if alle_erklaert else AUFKLAPP_HINWEIS
        hinweis = SPRACHEN[aktuelle_sprache].get('hinweis', hinweis)
        cells.append(md(f'### {titel} - Übungen\n\n{intro}\n\n{hinweis}'))
    else:
        cells.append(md(f'### {titel} - Übungen\n\n{intro}'))
    if setup_cell:
        cells.append(md(setup_cell['md']))
        cells.append(code(setup_cell['code']))
    ohne_code = SPRACHEN[aktuelle_sprache].get('ohne_codezellen', False)
    for s_i, s in enumerate(sections, 1):
        cells.append(md(f'## {s_i}. {s["title"]}'))
        for it in s['items']:
            if ohne_code:
                cells += zellen_ohne_code(it, aufklappbar and not loesung)
                continue
            if it['type'] == 'expl':
                if not loesung:
                    cells.append(md(it['md']))
                    if it['anhaenge']:
                        cells[-1]['attachments'] = png_anhang(it['anhaenge'])
                    if it['code'] is not None:
                        cells.append(code(it['code']))
                continue
            cells.append(md(task_md(it)))
            if it['anhaenge'] or (it['kind'] == 'normal' and it['bilder']):
                cells[-1]['attachments'] = png_anhang(it['anhaenge'])
                if it['kind'] == 'normal':
                    cells[-1]['attachments'].update(bilder_anhang(it))
            if loesung or it['kind'] == 'predict':
                cells.append(code(it['solution']))
            elif it['zelle']:
                cells.append(code(it['zelle']))
            elif it['given']:
                cells.append(code(it['given'] + '\n' + SPRACHEN[aktuelle_sprache]['platzhalter']))
            else:
                cells.append(code(SPRACHEN[aktuelle_sprache]['platzhalter']))
            if aufklappbar and not loesung and it['kind'] != 'predict':
                cells.append(md(loesung_md(it)))
            elif aufklappbar and not loesung and it['erklaerung']:
                cells.append(md(vorhersage_md(it)))
    for i, c in enumerate(cells):
        c['id'] = f'zelle-{i:03d}'  # feste IDs, damit Neugenerieren keine unnötigen Git-Änderungen erzeugt
        lines = c['source'].split('\n')
        c['source'] = [l + '\n' for l in lines[:-1]] + [lines[-1]]
    return {
        'cells': cells,
        'metadata': {
            'kernelspec': SPRACHEN[aktuelle_sprache]['kernelspec'],
            'language_info': SPRACHEN[aktuelle_sprache]['language_info']},
        'nbformat': 4, 'nbformat_minor': 5}


INTRO = '''Jeder Abschnitt beginnt mit kurzen Erklärungen und Beispielen. Führe die Beispiele aus und probiere sie ruhig ein wenig aus.
Danach folgen viele kleine Übungen. Wenn etwas vorgegeben ist, steht es schon in der Codezelle.'''


def generate(name, titel, intro=INTRO, aufklappbar=True, loesungsnotebook=False, sprache='python', ausfuehren=None,
             ausgabe_markdown=False, ordner='content', dateien=None, darstellung=None, zellen=None):
    """Schreibt <name>.ipynb nach ../<ordner>/ (Standard ../content/).
    aufklappbar: Lösungen aufklappbar unter jede Aufgabe schreiben.
    loesungsnotebook: zusätzlich ein getrenntes <name>_loesungen.ipynb schreiben (wird normalerweise nicht gebraucht).
    sprache: Schlüssel aus SPRACHEN ('python', 'sqlite' oder 'minizinc').
    ausfuehren: Funktion code -> (ausgabe, fehler, bilder) zum Prüfen der Zellen (Standard: Python mit run_mit_bildern).
    ordner: 'content' kommt auf die JupyterLite-Seite; 'extern' ist für Notebooks mit Paketen, die es im Browser nicht gibt
    (z. B. PyTorch, geöffnet in Google Colab).
    dateien: Namen von Dateien in ../<ordner>/, die das Notebook öffnet (z. B. Fotos). Sie werden beim Prüfen in den temporären
    Ordner kopiert (und vom Pyodide-Check nach Pyodide).
    darstellung: bei Sprachen ohne ausführbaren Code (z. B. 'minizinc') Funktion code -> Markdown für Code-Blöcke (Lösungen).
    zellen: ebenso Funktion code -> Liste von ('code'|'md', text) für die Codezellen (Beispiele, Vorgaben, Vorhersagen)."""
    global aktuelle_sprache, ausfuehrung, code_als_markdown, code_als_zellen
    aktuelle_sprache = sprache
    ausfuehrung = ausfuehren
    code_als_markdown = darstellung
    code_als_zellen = zellen
    globals()['ausgabe_markdown'] = ausgabe_markdown  # ausgabe_markdown: Ausgabe von ausfuehren ist schon Markdown (pandasnb.py)
    standard = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[0]))), ordner)
    beilagen[:] = [os.path.join(standard, name) for name in (dateien or [])]
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else standard)
    if check() != 0:
        print('nichts geschrieben')
        return
    varianten = [(f'{name}.ipynb', False)]
    if loesungsnotebook:
        varianten.append((f'{name}_loesungen.ipynb', True))
    for fname, loesung in varianten:
        nb = build(titel, intro, loesung, aufklappbar)  # erst bauen, dann schreiben: ein Fehler leert keine Datei
        with open(os.path.join(out, fname), 'w', encoding='utf-8') as f:
            json.dump(nb, f, ensure_ascii=False, indent=1)
            f.write('\n')
    print('geschrieben:', os.path.join(out, varianten[0][0]))
