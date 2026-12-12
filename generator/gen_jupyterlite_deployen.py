# Erzeugt ../extern/jupyterlite_deployen.ipynb (siehe nbgen.py): Arbeitsblatt für Kolleginnen und Kollegen,
# wie man eine JupyterLite-Seite baut und veröffentlicht (GitHub Pages, eigener Webserver).
# Mischform: Die Shell-Befehle und Konfigurationsdateien stehen als Markdown-Blöcke (sie laufen im Terminal, nicht im Notebook),
# die Python-Aufgaben (json, pathlib, urllib, Textverarbeitung) laufen überall (JupyterLite, Colab, lokal) und arbeiten
# mit einem kleinen Beispielprojekt aus der Setup-Zelle.
# Geprüft (lokal, jupyterlite-core 0.8.6, 2026-12-12): jupyter lite build/check/status/serve, jupyter_lite_config.json, overrides.json,
# jupyter-lite.json im Projektordner, --no-sourcemaps (69 MB -> 21 MB), Pyodide wird von cdn.jsdelivr.net geladen, Option --pyodide.
# Nicht geprüft: GitHub Actions auf einem fremden Repo, nginx/Apache, --pyodide mit eigenem Tarball.
# Nie mimetypes.guess_type() in erwarteten Ausgaben (Windows-Registry, .js unterscheidet sich zwischen Python 3.12 und 3.13).
from nbgen import sec, expl, task, predict, generate, setup


def t(text, given='', body='', kind='normal'):
    """Aufgabe, deren Lösung aus dem vorgegebenen Code plus body besteht."""
    task(text, given=given, solution=(given + '\n' + body) if given else body, kind=kind)


INTRO = '''Dieses Arbeitsblatt zeigt, wie man mit **JupyterLite** Python-Notebooks im Browser anbietet und die Seite **veröffentlicht**:
auf **GitHub Pages** (kostenlos, wird bei jedem Push neu gebaut) oder auf einem **eigenen Webserver**.
Es ist für Kolleginnen und Kollegen gedacht, die selbst Übungsnotebooks für ihren Kurs bereitstellen möchten.

Die **Shell-Befehle** (`pip`, `jupyter lite build`, `git`, `rsync`) stehen als Textblöcke da. Du führst sie in einem **Terminal** auf deinem Rechner aus,
sie laufen nicht in diesem Notebook. Die **Python-Aufgaben** sind kleine Programme, die genau das tun, was man rund um so ein Projekt braucht:
Ordner und Notebooks prüfen, Konfigurationsdateien (JSON) schreiben, Direktlinks bauen, eine Workflow-Datei auswerten. Sie laufen überall, auch hier im Browser.
Dazu legt die erste Zelle ein kleines **Übungsprojekt mit erfundenem Inhalt** an. Dein **eigenes** Projekt legst du im Terminal an (Abschnitt 2 und die Checkliste in Abschnitt 8). Beides ist getrennt.

Lege dieses Notebook am besten in einen **eigenen Ordner** (nicht in deinen echten Projektordner), denn die erste Zelle erzeugt darin einen Unterordner `projekt/`.

Vorausgesetzt werden Python-Grundlagen (Funktionen, Listen, Dictionaries, Dateien). Für die Veröffentlichung brauchst du auf deinem Rechner
Python 3.10 oder neuer, `git` und ein GitHub-Konto.

Jeder Abschnitt beginnt mit Erklärungen. Danach folgen Übungen. Wenn etwas vorgegeben ist, steht es schon in der Codezelle.'''

setup('''#### Beispielprojekt anlegen

**Führe diese Zelle zuerst aus.** Sie legt neben diesem Notebook den Ordner `projekt` an: ein kleines **Übungsprojekt mit erfundenem Inhalt** (Notebooks `uebung_a`, `uebung_b` usw. ohne echten Inhalt,
eine `requirements.txt`, eine `README.md`, eine Workflow-Datei für GitHub Actions und eine unvollständig gebaute Seite `_site`).
Es dient nur dazu, dass die Python-Aufgaben etwas zum Prüfen haben. **Dein eigenes Projekt hat damit nichts zu tun**: Das legst du im Terminal an (Abschnitt 2, Checkliste in Abschnitt 8).
Das Notebook funktioniert in jedem Ordner, am besten in einem eigenen Ordner statt in deinem echten Projektordner.
Wie die Zelle das macht, musst du nicht verstehen.''',
      r"""import json
import os


def notebook(kernel, zellen):
    meta = {'python3': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
            'xsqlite': {'display_name': 'SQLite', 'language': 'sqlite', 'name': 'xsqlite'}}[kernel]
    cells = []
    for nr in range(zellen):
        cells.append({'cell_type': 'code', 'execution_count': None, 'id': f'z{nr}', 'metadata': {}, 'outputs': [], 'source': ['print(1)']})
    return {'cells': cells, 'metadata': {'kernelspec': meta}, 'nbformat': 4, 'nbformat_minor': 5}


def schreibe(pfad, inhalt):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, 'w', encoding='utf-8') as f:
        f.write(inhalt)


for pfad, kernel, zellen in [('projekt/content/uebung_a.ipynb', 'python3', 3),
                             ('projekt/content/uebung_b.ipynb', 'python3', 5),
                             ('projekt/content/uebung_sql.ipynb', 'xsqlite', 4),
                             ('projekt/content/zusatz/uebung_c.ipynb', 'python3', 2)]:
    schreibe(pfad, json.dumps(notebook(kernel, zellen), indent=1))

schreibe('projekt/content/noten.csv', 'name;note\nAli;2\nBea;1\n')
schreibe('projekt/requirements.txt', 'jupyterlite-core==0.8.6\njupyterlite-pyodide-kernel==0.8.6\njupyter-server\n')
schreibe('projekt/README.md', '# Informatik-Übungen\n\n| Thema | Notebook |\n|---|---|\n| Uebung a | [uebung_a.ipynb](https://musterschule.github.io/informatik-uebungen/notebooks/index.html?path=uebung_a.ipynb) |\n')
schreibe('projekt/.github/workflows/deploy.yml', '''name: JupyterLite veröffentlichen

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: false

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: '3.12'
      - name: JupyterLite installieren
        run: pip install -r requirements.txt
      - name: Seite bauen
        run: jupyter lite build --contents content --output-dir _site
      - uses: actions/upload-pages-artifact@v5
        with:
          path: _site

  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - id: deployment
        uses: actions/deploy-pages@v5
''')
schreibe('projekt/_site/index.html', '<!DOCTYPE html>\n')
schreibe('projekt/_site/jupyter-lite.json', '{"jupyter-config-data": {"appName": "JupyterLite"}}\n')
schreibe('projekt/_site/service-worker.js', '// Service Worker\n')
print('Beispielprojekt angelegt: projekt/')""")

# ---------------------------------------------------------------- 1
sec('Was ist JupyterLite?')
expl('''#### Python im Browser

**JupyterLite** ist eine Jupyter-Umgebung (Notebooks, Editor, Dateiverwaltung), die **komplett im Browser** läuft. Es gibt **keinen Server**, der Python ausführt:
Der Python-Interpreter (**Pyodide**, Python als WebAssembly) läuft im Browser der Schülerin oder des Schülers.

Für dich als Anbieter heißt das:

- Die ganze Seite besteht aus **statischen Dateien** (HTML, JavaScript, JSON, die Notebooks). Du brauchst nur einen Ort, der Dateien ausliefert.
- Es gibt keine Benutzerkonten und keine Last auf deinem Server: Jede Rechnung läuft auf dem Rechner der Lernenden.
- Gespeichert wird **im Browser** der Lernenden (nicht bei dir). Wer ein Notebook schon geöffnet und gespeichert hat, sieht spätere Änderungen von dir nicht automatisch.
- Nicht alles geht: Es gibt zum Beispiel kein Tkinter und kein turtle. Threads, Subprozesse und Netzwerk-Sockets gehen nicht oder nur eingeschränkt.

Die Seite entsteht in zwei Schritten: **bauen** (aus Notebooks und Konfiguration wird ein Ordner mit der fertigen Seite) und **veröffentlichen** (der Ordner kommt auf einen Webserver).''', None)
expl('''#### Ein Projekt und seine Ordner

Ein typisches Projekt (so ist auch das Übungsprojekt aus der Setup-Zelle aufgebaut):

```text
projekt/
├── content/                  die Notebooks (und Dateien, die sie brauchen, z. B. noten.csv)
├── requirements.txt          welche Pakete (mit Version) zum Bauen installiert werden
├── README.md                 Linktabelle
└── .github/workflows/
    └── deploy.yml            baut und veröffentlicht bei jedem Push (GitHub Pages)
```

Beim Bauen entsteht ein weiterer Ordner, hier `_site/`, der die fertige Seite enthält. Er wird **nicht** ins Repository eingecheckt, sondern jedes Mal neu erzeugt.

Für die Aufgaben brauchst du das Modul `pathlib`. Mit `Path('ordner/datei.txt')` beschreibt man einen Pfad.
`pfad.name` ist der Dateiname, `pfad.stem` der Name ohne Endung, `pfad.suffix` die Endung, `pfad.parent` der Ordner darüber.
`ordner.rglob('*.ipynb')` liefert **alle** passenden Dateien in einem Ordner und allen Unterordnern, `ordner.glob('*.ipynb')` nur die direkt im Ordner.
`pfad.relative_to(ordner)` kürzt den Pfad auf den Teil unterhalb von `ordner`, und `pfad.as_posix()` schreibt ihn mit `/`.''',
     """from pathlib import Path

datei = Path('projekt/content/zusatz/uebung_c.ipynb')
print(datei.name)
print(datei.stem)
print(datei.suffix)
print(datei.parent.as_posix())
print(datei.parent.name)

content = Path('projekt/content')
for pfad in sorted(content.glob('*.ipynb')):
    print(pfad.name)
print(len(list(content.rglob('*.ipynb'))))""")

predict("""from pathlib import Path

p = Path('projekt/content/uebung_b.ipynb')
print(p.stem + '.html')
print(p.parent.name)
print(p.suffix == '.ipynb')""", erklaerung='''`stem` ist der Dateiname ohne Endung (`uebung_b`), daran hängt der Text `.html`. `parent` ist der Ordner `projekt/content`, sein `name` ist `content`.
Die Endung ist `.ipynb`, der Vergleich ist wahr.

```
uebung_b.html
content
True
```''')
predict("""from pathlib import Path

content = Path('projekt/content')
direkt = list(content.glob('*.ipynb'))
alle = list(content.rglob('*.ipynb'))
print(len(direkt), len(alle))""", erklaerung='''`glob('*.ipynb')` findet nur Notebooks direkt in `content` (`uebung_a`, `uebung_b`, `uebung_sql`: drei). `rglob` sucht auch in Unterordnern und findet zusätzlich `zusatz/uebung_c.ipynb`: vier.

```
3 4
```''')
t('''Gib alle Dateien im Ordner `projekt` und in allen Unterordnern aus, **einen Pfad pro Zeile**, relativ zu `projekt` (mit `/`) und **alphabetisch sortiert**. Nimm `rglob('*')` und gib nur Dateien aus (`pfad.is_file()`).
Die Liste zeigt dir den Aufbau des Projekts.''',
  given='from pathlib import Path\n', body="""ordner = Path('projekt')
zeilen = []
for pfad in ordner.rglob('*'):
    if pfad.is_file():
        zeilen.append(pfad.relative_to(ordner).as_posix())
for zeile in sorted(zeilen):
    print(zeile)""")
t('''Zähle die Dateien in `projekt/content` und allen Unterordnern **nach Endung** (`.ipynb`, `.csv`, ...). Gib das Dictionary mit den Anzahlen aus, nach Endung sortiert (z. B. `{'.csv': 1, '.ipynb': 4}`).''',
  given='from pathlib import Path\n', body="""anzahl = {}
for pfad in Path('projekt/content').rglob('*'):
    if pfad.is_file():
        endung = pfad.suffix
        anzahl[endung] = anzahl.get(endung, 0) + 1
print(dict(sorted(anzahl.items())))""")
t('''Gib die **Namen** aller Notebooks aus, die direkt in `projekt/content` liegen (ohne Endung, alphabetisch), jeweils als `- <name>`. Gib danach `Gesamt: <anzahl>` aus.''',
  given='from pathlib import Path\n', body="""namen = []
for pfad in Path('projekt/content').glob('*.ipynb'):
    namen.append(pfad.stem)
for name in sorted(namen):
    print('-', name)
print('Gesamt:', len(namen))""")

# ---------------------------------------------------------------- 2
sec('Lokal bauen und ausprobieren')
expl('''#### Installieren

JupyterLite besteht aus dem Kern (`jupyterlite-core`) und einem Python-Kernel für den Browser (`jupyterlite-pyodide-kernel`). Beides kommt per `pip` in eine **virtuelle Umgebung**,
damit dein restliches Python sauber bleibt. In einem Terminal im Projektordner:

```bash
python -m venv venv
venv\\Scripts\\activate          # Windows;  macOS/Linux:  source venv/bin/activate
pip install jupyterlite-core==0.8.6 jupyterlite-pyodide-kernel==0.8.6 jupyter-server==2.21.1
```

(Das sind die Versionen, mit denen dieses Arbeitsblatt geprüft wurde. `jupyter-server` braucht man für `jupyter lite serve`.)

Statt die Pakete einzeln aufzuschreiben, legt man sie in eine **`requirements.txt`** (eine Zeile pro Paket) und installiert mit `pip install -r requirements.txt`.
**Schreibe die Versionen mit `==` fest.** Sonst kann ein Update von JupyterLite die Seite verändern, ohne dass du etwas getan hast.''', None)
expl('''#### Bauen und ansehen

```bash
jupyter lite build --contents content --output-dir _site
```

Das dauert nur ein paar Sekunden. Es kopiert die Notebooks aus `content/` in die Seite (`_site/files/`), legt eine Dateiliste an (`_site/api/contents/all.json`)
und trägt die Kernel ein. Die Seite ist dann etwa **70 MB** groß (davon ein großer Teil Quelltext-Zuordnungen; mit der Option `--no-sourcemaps` sind es nur etwa 21 MB).

Ansehen kannst du die Seite **nur über einen Webserver**, nicht durch Doppelklick auf `index.html` (`file://` geht nicht). Am einfachsten:

```bash
jupyter lite serve --output-dir _site --port 8000
```

oder mit dem eingebauten Webserver von Python:

```bash
cd _site
python -m http.server 8000
```

Dann im Browser `http://localhost:8000/` öffnen. Ein einzelnes Notebook öffnet der **Direktlink**: `http://localhost:8000/notebooks/index.html?path=uebung_a.ipynb`
(für die Lab-Oberfläche mit Dateibrowser: `lab/index.html?path=...`).

Mit `jupyter lite check` prüft JupyterLite die gebaute Seite, mit `jupyter lite status` zeigt es, was ein Bau tun würde.''', None)
expl('''#### Die Befehle aus einer Konfigurationsdatei

Die Optionen (`--contents`, `--output-dir`) muss man nicht jedes Mal tippen. In der Datei **`jupyter_lite_config.json`** im Projektordner stehen sie einmal:

```json
{
  "LiteBuildConfig": {
    "contents": ["content"],
    "output_dir": "_site"
  }
}
```

Dann genügt `jupyter lite build`. Die Datei ist JSON. Mit dem Modul `json` schreibt und liest man sie in Python:
`json.dump(daten, datei, indent=2)` schreibt ein Dictionary schön eingerückt in eine geöffnete Datei, `json.load(datei)` liest es zurück.
Achtung: JSON verlangt **doppelte** Anführungszeichen. Ein mit `str()` ausgegebenes Python-Dictionary (mit `'`) ist **kein** gültiges JSON.''',
     """import json

config = {'LiteBuildConfig': {'contents': ['content'], 'output_dir': '_site'}}

with open('projekt/jupyter_lite_config.json', 'w', encoding='utf-8') as f:
    json.dump(config, f, indent=2)

with open('projekt/jupyter_lite_config.json', encoding='utf-8') as f:
    gelesen = json.load(f)
print(gelesen['LiteBuildConfig']['contents'])
print(gelesen == config)""")
expl('''#### Ein Notebook ist eine JSON-Datei

Auch die `.ipynb`-Datei ist JSON. Wichtig für JupyterLite sind darin die Zellen (`cells`) und der **Kernel** unter `metadata → kernelspec → name`: `python3` für normales Python,
andere Namen (z. B. `xsqlite` für SQL) brauchen einen zusätzlichen Kernel in der Seite.''',
     """import json

with open('projekt/content/uebung_sql.ipynb', encoding='utf-8') as f:
    nb = json.load(f)
print(nb['metadata']['kernelspec']['name'])
print(len(nb['cells']))""")
expl('''#### Zwei Stolperfallen bei den Inhalten

- Lege die Notebooks **flach** in `content/` (ohne Unterordner). JupyterLite hängt beim **Herunterladen** eines Notebooks aus einem Unterordner sonst den Ordnernamen an den Dateinamen an.
  Dateien, die ein Notebook öffnet (z. B. `noten.csv`), liegen **neben** dem Notebook.
- Alles in `content/` ist öffentlich lesbar. Lösungen oder Klausuraufgaben gehören nicht hinein.''', None)

predict("""import json

daten = {'name': 'Ali', 'noten': [2, 1]}
print(json.dumps(daten))
print(str(daten))""", erklaerung='''`json.dumps` erzeugt gültiges JSON mit **doppelten** Anführungszeichen, `str()` gibt die Python-Schreibweise mit einfachen Anführungszeichen aus. Beides sieht ähnlich aus, nur das erste kann ein JSON-Leser lesen.

```
{"name": "Ali", "noten": [2, 1]}
{'name': 'Ali', 'noten': [2, 1]}
```''')
t('''Baue den Befehl zum Bauen als Text und gib ihn aus. Er soll `jupyter lite build --contents content --output-dir _site` lauten. Der Inhaltsordner und der Ausgabeordner stehen in Variablen und werden mit einem f-String eingesetzt.''',
  given="inhalt = 'content'\nausgabe = '_site'\n", body="""befehl = f'jupyter lite build --contents {inhalt} --output-dir {ausgabe}'
print(befehl)""")
t('''Schreibe die Datei `projekt/overrides.json`: Sie legt das **dunkle Design** fest und hat den Inhalt `{"@jupyterlab/apputils-extension:themes": {"theme": "JupyterLab Dark"}}`.
Lies sie danach wieder ein und gib das Design aus (`JupyterLab Dark`).''',
  given='import json\n', body="""einstellungen = {'@jupyterlab/apputils-extension:themes': {'theme': 'JupyterLab Dark'}}
with open('projekt/overrides.json', 'w', encoding='utf-8') as f:
    json.dump(einstellungen, f, indent=2)

with open('projekt/overrides.json', encoding='utf-8') as f:
    gelesen = json.load(f)
print(gelesen['@jupyterlab/apputils-extension:themes']['theme'])""")
t('''Schreibe die Datei `projekt/jupyter-lite.json` mit dem Namen der Seite: `{"jupyter-lite-schema-version": 0, "jupyter-config-data": {"appName": "Informatik-Übungen"}}`.
Lies sie danach wieder ein und gib den Namen aus. Achte beim Schreiben auf `encoding='utf-8'` und `ensure_ascii=False` (damit das `Ü` lesbar bleibt).''',
  given='import json\n', body="""seite = {'jupyter-lite-schema-version': 0, 'jupyter-config-data': {'appName': 'Informatik-Übungen'}}
with open('projekt/jupyter-lite.json', 'w', encoding='utf-8') as f:
    json.dump(seite, f, indent=2, ensure_ascii=False)

with open('projekt/jupyter-lite.json', encoding='utf-8') as f:
    print(json.load(f)['jupyter-config-data']['appName'])""")
t('''Lies **jedes** Notebook in `projekt/content` (auch in Unterordnern, alphabetisch nach Pfad sortiert) und gib eine Zeile aus: `<pfad relativ zu content>: <kernel>, <anzahl> Zellen`.''',
  given='import json\nfrom pathlib import Path\n', body="""content = Path('projekt/content')
for pfad in sorted(content.rglob('*.ipynb')):
    with open(pfad, encoding='utf-8') as f:
        nb = json.load(f)
    kernel = nb['metadata']['kernelspec']['name']
    print(f'{pfad.relative_to(content).as_posix()}: {kernel}, {len(nb["cells"])} Zellen')""")
t('''Prüfe, ob alle Notebooks **flach** in `projekt/content` liegen. Gib für jedes Notebook, das in einem Unterordner liegt, eine Zeile `Unterordner: <pfad relativ zu content>` aus (alphabetisch). Gibt es keins, gib `Alles flach` aus.''',
  given='from pathlib import Path\n', body="""content = Path('projekt/content')
verschachtelt = []
for pfad in content.rglob('*.ipynb'):
    if pfad.parent != content:
        verschachtelt.append(pfad.relative_to(content).as_posix())

if len(verschachtelt) == 0:
    print('Alles flach')
else:
    for pfad in sorted(verschachtelt):
        print('Unterordner:', pfad)""")
t('''Lies `projekt/requirements.txt` ein und mache daraus ein Dictionary `paket → version`. Jede Zeile hat die Form `name==version`. Zeilen **ohne** `==` bekommen den Wert `None`.
Gib das Dictionary aus.''',
  body="""pakete = {}
with open('projekt/requirements.txt', encoding='utf-8') as f:
    for zeile in f:
        zeile = zeile.strip()
        if zeile == '':
            continue
        if '==' in zeile:
            name, version = zeile.split('==')
            pakete[name] = version
        else:
            pakete[zeile] = None
print(pakete)""")
t('''Das Dictionary `pakete` ist vorgegeben. Gib für jedes Paket **ohne** festgelegte Version (Wert `None`) die Zeile `Version fehlt: <name>` aus. Gib danach `Alles festgelegt` aus, wenn es keine solche Zeile gab.''',
  given="pakete = {'jupyterlite-core': '0.8.6', 'jupyterlite-pyodide-kernel': '0.8.6', 'jupyter-server': None}\n",
  body="""fehlt = 0
for name in pakete:
    if pakete[name] is None:
        print('Version fehlt:', name)
        fehlt += 1
if fehlt == 0:
    print('Alles festgelegt')""")
t('''`jupyterlite-core` und `jupyterlite-pyodide-kernel` müssen **dieselbe Version** haben. Die Versionen sind als Texte vorgegeben. Zerlege sie mit `split('.')` in Zahlen und gib `passt` aus, wenn alle drei Zahlen gleich sind, sonst `Versionen passen nicht zusammen`.
Teste auch mit `kern = '0.8.5'`.''',
  given="kern = '0.8.6'\nkernel = '0.8.6'\n", body="""teile_kern = kern.split('.')
teile_kernel = kernel.split('.')
gleich = True
for i in range(3):
    if int(teile_kern[i]) != int(teile_kernel[i]):
        gleich = False
if gleich:
    print('passt')
else:
    print('Versionen passen nicht zusammen')""")
task('''Die Zelle soll `projekt/gebaut.json` schreiben und prüfen, ob die Datei gültiges JSON ist. Sie schreibt das Dictionary mit `str()`, deshalb gibt sie `Gültig: False` aus. Verbessere den Code mit dem Modul `json`, sodass `Gültig: True` ausgegeben wird.''',
     zelle="""import json

daten = {'contents': ['content'], 'output_dir': '_site'}
with open('projekt/gebaut.json', 'w', encoding='utf-8') as f:
    f.write(str(daten))

try:
    with open('projekt/gebaut.json', encoding='utf-8') as f:
        json.load(f)
    print('Gültig: True')
except json.JSONDecodeError:
    print('Gültig: False')""",
     solution="""import json

daten = {'contents': ['content'], 'output_dir': '_site'}
with open('projekt/gebaut.json', 'w', encoding='utf-8') as f:
    json.dump(daten, f)

try:
    with open('projekt/gebaut.json', encoding='utf-8') as f:
        json.load(f)
    print('Gültig: True')
except json.JSONDecodeError:
    print('Gültig: False')""")

# ---------------------------------------------------------------- 3
sec('Direktlinks und Linktabelle')
expl('''#### Wie sieht ein Link aus?

Jedes Notebook in `content/` hat einen **Direktlink** nach diesem Muster:

```text
<adresse der seite>/notebooks/index.html?path=<dateiname>.ipynb
```

Bei GitHub Pages ist die Adresse der Seite `https://<konto>.github.io/<repository>/`. Mit `lab/index.html?path=...` statt `notebooks/index.html?path=...` öffnet sich dasselbe Notebook in der Lab-Oberfläche.
Der Link wird in die `README.md` oder auf die Kursseite eingetragen, damit die Lernenden mit einem Klick im Notebook sind.

Enthält ein Dateiname Leerzeichen oder Umlaute, muss er in der Adresse **kodiert** werden: `urllib.parse.quote(text)` macht daraus z. B. `%C3%9Cbung%201.ipynb`. Besser sind Dateinamen ohne Leerzeichen und Umlaute.
`urllib.parse.urljoin(basis, pfad)` setzt eine Adresse aus Basis und Pfad zusammen. Die Basis muss auf `/` enden.''',
     """from urllib.parse import quote, urljoin

basis = 'https://musterschule.github.io/informatik-uebungen/'
name = 'uebung_b.ipynb'
print(urljoin(basis, 'notebooks/index.html?path=' + quote(name)))
print(quote('Übung 1.ipynb'))""")
expl('''#### Die Linktabelle der `README.md`

Die Zeilen der Tabelle haben die Form `| Thema | [datei.ipynb](link) |`. Das Beispielprojekt hat in seiner `README.md` erst eine Zeile. Mit einem kleinen Programm lässt sich die Tabelle für alle Notebooks automatisch erzeugen,
sodass man nichts vergisst.''', None)

predict("""from urllib.parse import quote

print(quote('a b.ipynb'))
print(quote('Übung.ipynb'))""", erklaerung='''`quote` ersetzt das Leerzeichen durch `%20`. Der Umlaut `Ü` wird zu seinen UTF-8-Bytes `%C3%9C`.

```
a%20b.ipynb
%C3%9Cbung.ipynb
```''')
predict("""from urllib.parse import urljoin

basis = 'https://x.github.io/kurs/'
print(urljoin(basis, 'notebooks/index.html?path=a.ipynb'))
print(urljoin('https://x.github.io/kurs', 'index.html'))""", erklaerung='''Endet die Basis auf `/`, wird der Pfad **angehängt**. Fehlt der `/` am Ende, wird das letzte Stück der Basis (`kurs`) **ersetzt**, und `kurs` geht verloren. Deshalb: Basis immer mit `/` am Ende.

```
https://x.github.io/kurs/notebooks/index.html?path=a.ipynb
https://x.github.io/index.html
```''')
t('''Baue den **Direktlink** zum Notebook `uebung_a.ipynb` und gib ihn aus. Basis und Dateiname sind vorgegeben. Das Ergebnis lautet `https://musterschule.github.io/informatik-uebungen/notebooks/index.html?path=uebung_a.ipynb`.''',
  given="basis = 'https://musterschule.github.io/informatik-uebungen/'\nname = 'uebung_a.ipynb'\n",
  body="""print(basis + 'notebooks/index.html?path=' + name)""")
t('''Gib die Direktlinks **aller Notebooks, die direkt in `projekt/content` liegen**, aus, alphabetisch, ein Link pro Zeile. Zusätzlich soll der Name mit `quote()` kodiert werden. Basis und Muster wie oben.''',
  given="""from pathlib import Path
from urllib.parse import quote

basis = 'https://musterschule.github.io/informatik-uebungen/'
""", body="""namen = []
for pfad in Path('projekt/content').glob('*.ipynb'):
    namen.append(pfad.name)
for name in sorted(namen):
    print(basis + 'notebooks/index.html?path=' + quote(name))""")
t('''Erzeuge die **Tabellenzeilen** für die `README.md`: Für jedes Notebook, das direkt in `projekt/content` liegt (alphabetisch), eine Zeile `| <Thema> | [<datei>](<link>) |`.
Das Thema entsteht aus dem Dateinamen ohne Endung: `_` wird zu einem Leerzeichen, der erste Buchstabe wird groß (`uebung sql` → `Uebung sql`: Verwende `replace()` und `capitalize()`).''',
  given="""from pathlib import Path

basis = 'https://musterschule.github.io/informatik-uebungen/'
""", body="""namen = []
for pfad in Path('projekt/content').glob('*.ipynb'):
    namen.append(pfad)
for pfad in sorted(namen):
    thema = pfad.stem.replace('_', ' ').capitalize()
    link = basis + 'notebooks/index.html?path=' + pfad.name
    print(f'| {thema} | [{pfad.name}]({link}) |')""")
t('''Welche Notebooks aus `projekt/content` (direkt im Ordner) stehen noch **nicht** in der `projekt/README.md`? Lies die README als Text ein und prüfe für jedes Notebook, ob sein Dateiname (z. B. `uebung_b.ipynb`) im Text vorkommt (`in`).
Gib die fehlenden **alphabetisch** aus, ein Name pro Zeile, mit `Fehlt: ` davor.''',
  given='from pathlib import Path\n', body="""with open('projekt/README.md', encoding='utf-8') as f:
    readme = f.read()

namen = []
for pfad in Path('projekt/content').glob('*.ipynb'):
    namen.append(pfad.name)
for name in sorted(namen):
    if name not in readme:
        print('Fehlt:', name)""")
t('''Erzeuge die Datei `projekt/links.txt`: Sie enthält die Direktlinks aller Notebooks direkt in `projekt/content` (alphabetisch, ein Link pro Zeile). Lies die Datei danach wieder ein und gib **die Anzahl der Zeilen** und die **erste Zeile** aus.''',
  given="""from pathlib import Path

basis = 'https://musterschule.github.io/informatik-uebungen/'
""", body="""namen = []
for pfad in Path('projekt/content').glob('*.ipynb'):
    namen.append(pfad.name)

with open('projekt/links.txt', 'w', encoding='utf-8') as f:
    for name in sorted(namen):
        f.write(basis + 'notebooks/index.html?path=' + name + '\\n')

with open('projekt/links.txt', encoding='utf-8') as f:
    zeilen = f.read().splitlines()
print(len(zeilen))
print(zeilen[0])""")

# ---------------------------------------------------------------- 4
sec('Pakete und Grenzen im Browser')
expl('''#### Was im Browser verfügbar ist

Der Python-Kernel läuft mit **Pyodide**. Pyodide bringt viele Pakete schon mit (z. B. `numpy`, `pandas`, `matplotlib`, `scipy`, `scikit-learn`, `networkx`, `pillow`), andere kann man im Notebook nachladen:

```python
%pip install paketname          # in einer Notebook-Zelle (benutzt piplite / micropip)
```

Das geht nur für Pakete, die es in **reinem Python** gibt oder die für Pyodide gebaut sind. Pakete mit C-Erweiterungen, die niemand für Pyodide gebaut hat (z. B. PyTorch), laufen nicht.
Nicht verfügbar sind außerdem Tkinter und turtle, Threads und Subprozesse funktionieren nicht richtig, und es gibt kein `input()` im üblichen Sinn.

**Wo kommt der Code her?** Beim ersten Start lädt der Browser Pyodide und die Pakete vom **CDN `cdn.jsdelivr.net`** (in der gebauten Seite steht z. B. `https://cdn.jsdelivr.net/pyodide/v314.0.6/...`).
Das Schulnetz muss diese Adresse also erreichen können. Wer die Seite ohne Internet anbieten will, kann Pyodide mit `jupyter lite build --pyodide <pfad-oder-url-zu-einem-pyodide-tarball>` mit in die Seite packen. Dieses Arbeitsblatt hat das **nicht** ausprobiert.
Die Seite wird dadurch deutlich größer.

**Versionen:** Welche Python- und Paketversionen die Lernenden bekommen, bestimmt die Pyodide-Version, nicht dein Rechner. Prüfe Ausgaben, die vom Paket abhängen, deshalb im Browser oder mit einer passenden Umgebung.''', None)
expl('''#### Weitere Kernel

Mit zusätzlichen Paketen lassen sich weitere Kernel in die Seite einbauen, zum Beispiel ein **SQL-Kernel** (`jupyterlite-xeus` mit `xeus-sqlite`). Der braucht beim Bauen zusätzlich `micromamba` und eine `environment.yml`.
**Installiere `jupyterlite-xeus` nur, wenn du das wirklich brauchst:** Das Paket schaltet sich in **jeden** `jupyter lite build` ein und bricht ohne `environment.yml` mit der Meldung `Either prefix or environment_file must be set` ab. Eine reine Python-Seite braucht es nicht.
Die Seite wird dadurch einige Megabyte größer. Für Einsteiger lohnt sich das erst, wenn die Python-Seite läuft.''', None)

predict("""verfuegbar = {'numpy': '2.4.6', 'pandas': '3.0.2'}
for name in ['numpy', 'torch', 'pandas']:
    print(name, name in verfuegbar)""", erklaerung='''`name in verfuegbar` prüft, ob der Name ein **Schlüssel** des Dictionaries ist. `numpy` und `pandas` sind es, `torch` nicht.

```
numpy True
torch False
pandas True
```''')
t('''Das Dictionary `pyodide` enthält Pakete, die im Browser mitgeliefert werden (Name → Version). Die Liste `gewuenscht` enthält die Pakete, die dein Kurs braucht. Gib für jedes `<name>: ok (<version>)` oder `<name>: fehlt` aus, in der Reihenfolge der Liste.''',
  given="""pyodide = {'numpy': '2.4.6', 'pandas': '3.0.2', 'pillow': '12.2.0', 'scipy': '1.18.0', 'networkx': '3.6.1'}
gewuenscht = ['numpy', 'pillow', 'torch', 'networkx', 'tkinter']
""", body="""for name in gewuenscht:
    if name in pyodide:
        print(f'{name}: ok ({pyodide[name]})')
    else:
        print(f'{name}: fehlt')""")
t('''Gib aus der Liste `module` alle Module aus, die im Browser **nicht** funktionieren (`tkinter` und `turtle`), alphabetisch, ein Modul pro Zeile. Danach `Gesamt: <anzahl>`.''',
  given="module = ['math', 'tkinter', 'json', 'turtle', 'random']\nnicht_im_browser = ['tkinter', 'turtle']\n",
  body="""gefunden = []
for name in module:
    if name in nicht_im_browser:
        gefunden.append(name)
for name in sorted(gefunden):
    print(name)
print('Gesamt:', len(gefunden))""")
t('''Schreibe für die Pakete des Dictionaries `benutzt` den Inhalt einer `requirements.txt` (eine Zeile `name==version` pro Paket, **alphabetisch nach Name**) in die Datei `projekt/requirements_kurs.txt`. Lies sie wieder ein und gib sie aus.''',
  given="benutzt = {'pandas': '3.0.2', 'numpy': '2.4.6', 'pillow': '12.2.0'}\n",
  body="""with open('projekt/requirements_kurs.txt', 'w', encoding='utf-8') as f:
    for name in sorted(benutzt):
        f.write(f'{name}=={benutzt[name]}\\n')

with open('projekt/requirements_kurs.txt', encoding='utf-8') as f:
    print(f.read(), end='')""")
t('''Beim Bauen muss die Seite nicht unnötig groß sein. Mit `--no-sourcemaps` sind es etwa 21 MB statt 69 MB. Berechne mit den Variablen, **um wie viel Prozent** die Seite dadurch kleiner wird, und gib das Ergebnis **gerundet auf ganze Prozent** aus (`Kleiner um 70 %`).''',
  given='mit = 69\nohne = 21\n', body="""ersparnis = (mit - ohne) / mit * 100
print(f'Kleiner um {ersparnis:.0f} %')""")

# ---------------------------------------------------------------- 5
sec('Veröffentlichen mit GitHub Pages')
expl('''#### Der Ablauf im Überblick

1. **Repository anlegen** auf github.com (z. B. `informatik-uebungen`). Es kann öffentlich sein: Die Seite ist ohnehin öffentlich lesbar.
2. Das Projekt hochladen: `content/`, `requirements.txt`, `README.md` und die Workflow-Datei `.github/workflows/deploy.yml`. Den Ordner `_site` **nicht** einchecken (er wird bei jedem Lauf neu gebaut).
3. Im Repository unter **Settings → Pages** als *Source* **GitHub Actions** wählen. Das ist nötig, damit der Workflow veröffentlichen darf.
4. Pushen. Der Workflow startet automatisch (Reiter **Actions**). Wenn er grün ist, steht die Seite unter `https://<konto>.github.io/<repository>/`.

```bash
git init
git add content requirements.txt README.md .github
git commit -m "JupyterLite-Seite"
git branch -M main
git remote add origin https://github.com/<konto>/<repository>.git
git push -u origin main
```

Bei jedem weiteren Push auf `main` wird die Seite in etwa einer Minute neu gebaut. Neue Notebooks einfach nach `content/` legen, committen und pushen.

Hinweis: Wenn du die Datei `.github/workflows/deploy.yml` über die Kommandozeile pushst, braucht dein Zugriffstoken das Recht **`workflow`**. Sonst lehnt GitHub den Push ab. Der Webbrowser (Datei hochladen) hat das Problem nicht.''', None)
expl('''#### Die Workflow-Datei Zeile für Zeile

Die Datei `.github/workflows/deploy.yml` beschreibt, was GitHub bei jedem Push tut. Sie ist in **YAML** geschrieben (Einrückung gibt die Struktur an).

```yaml
name: JupyterLite veröffentlichen
on:
  push:
    branches: [main]            # bei jedem Push auf main
  workflow_dispatch:            # und auf Knopfdruck im Reiter Actions

permissions:                    # Rechte des Workflows
  contents: read
  pages: write                  # darf auf GitHub Pages veröffentlichen
  id-token: write               # nötig für die Pages-Veröffentlichung

jobs:
  build:                        # Job 1: Seite bauen
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7            # Repository holen
      - uses: actions/setup-python@v7        # Python installieren
        with:
          python-version: '3.12'
      - run: pip install -r requirements.txt # JupyterLite installieren
      - run: jupyter lite build --contents content --output-dir _site
      - uses: actions/upload-pages-artifact@v5
        with:
          path: _site                        # diesen Ordner veröffentlichen
  deploy:                       # Job 2: veröffentlichen
    needs: build
    runs-on: ubuntu-latest
    environment:
      name: github-pages
    steps:
      - uses: actions/deploy-pages@v5
```

Die `uses:`-Zeilen sind fertige Bausteine („Actions“), `run:` führt einen Shell-Befehl aus. Die Versionsnummern (`@v7`) ändern sich mit der Zeit: Wenn GitHub eine Warnung zeigt, die Version in der Workflow-Datei erhöhen.''', None)
expl('''#### Die Datei mit Python lesen

Das Beispielprojekt enthält eine fertige `deploy.yml`. Ohne YAML-Bibliothek lässt sich eine solche Datei mit einfachen Textmethoden auswerten:
`text.splitlines()` zerlegt in Zeilen, `zeile.strip()` entfernt Einrückung, `zeile.startswith('...')` prüft den Anfang, `zeile.split(':', 1)` trennt am ersten Doppelpunkt.''',
     """with open('projekt/.github/workflows/deploy.yml', encoding='utf-8') as f:
    zeilen = f.read().splitlines()

print(len(zeilen))
for zeile in zeilen:
    if zeile.strip().startswith('run:'):
        print(zeile.strip().split(':', 1)[1].strip())""")

predict("""zeile = '      - uses: actions/checkout@v7'
teil = zeile.strip().split(':', 1)[1].strip()
print(teil)
print(teil.split('@')[1])""", erklaerung='''`strip()` entfernt die Einrückung. `split(':', 1)` trennt am **ersten** Doppelpunkt, der Teil danach ist `actions/checkout@v7` (nach `strip()`). `split('@')` zerlegt daran in `actions/checkout` und `v7`, Index `1` ist die Version.

```
actions/checkout@v7
v7
```''')
t('''Lies `projekt/.github/workflows/deploy.yml` ein. Gib alle Bausteine aus, die mit `uses:` eingebunden sind, in der Reihenfolge der Datei, ein Baustein pro Zeile (z. B. `actions/checkout@v7`). Die Zeilen beginnen nach der Einrückung mit `- uses:` oder mit `uses:`.''',
  body="""with open('projekt/.github/workflows/deploy.yml', encoding='utf-8') as f:
    zeilen = f.read().splitlines()

for zeile in zeilen:
    text = zeile.strip()
    if text.startswith('- uses:') or text.startswith('uses:'):
        print(text.split('uses:')[1].strip())""")
t('''Gib die **Python-Version** aus, die der Workflow benutzt (die Zeile `python-version: '3.12'`), ohne Anführungszeichen (`3.12`).''',
  body="""with open('projekt/.github/workflows/deploy.yml', encoding='utf-8') as f:
    zeilen = f.read().splitlines()

for zeile in zeilen:
    text = zeile.strip()
    if text.startswith('python-version:'):
        print(text.split(':', 1)[1].strip().strip("'"))""")
t('''Gib den **Build-Befehl** aus, also den `run:`-Befehl, der mit `jupyter lite build` beginnt.''',
  body="""with open('projekt/.github/workflows/deploy.yml', encoding='utf-8') as f:
    zeilen = f.read().splitlines()

for zeile in zeilen:
    text = zeile.strip()
    if text.startswith('run: jupyter lite build'):
        print(text.split(':', 1)[1].strip())""")
t('''Prüfe die Rechte (`permissions`) im Workflow. Für jedes der drei benötigten Rechte `contents: read`, `pages: write` und `id-token: write` soll eine Zeile `<recht>: ok` oder `<recht>: fehlt` ausgegeben werden. Ein Recht ist vorhanden, wenn der Text des Rechts in einer Zeile der Datei vorkommt.''',
  given="benoetigt = ['contents: read', 'pages: write', 'id-token: write']\n",
  body="""with open('projekt/.github/workflows/deploy.yml', encoding='utf-8') as f:
    text = f.read()

for recht in benoetigt:
    if recht in text:
        print(f'{recht}: ok')
    else:
        print(f'{recht}: fehlt')""")
t('''Gib die Namen der beiden **Jobs** aus (`build` und `deploy`). Ein Job-Name ist eine Zeile **mit genau zwei Leerzeichen Einrückung**, die mit `:` endet, und zwar nur **nach** der Zeile `jobs:`.''',
  body="""with open('projekt/.github/workflows/deploy.yml', encoding='utf-8') as f:
    zeilen = f.read().splitlines()

im_jobs_block = False
for zeile in zeilen:
    if zeile == 'jobs:':
        im_jobs_block = True
    elif im_jobs_block and zeile.startswith('  ') and not zeile.startswith('   ') and zeile.endswith(':'):
        print(zeile.strip().rstrip(':'))""")
t('''Schreibe eine Funktion `workflow(inhalt, python)`, die den Text einer **kleinen Workflow-Datei** zurückgibt. In ihr stehen der Inhaltsordner (`--contents <inhalt>`) und die Python-Version (`python-version: '<python>'`).
Gib damit `workflow('content', '3.12')` aus.''',
  body="""def workflow(inhalt, python):
    return f'''      - uses: actions/setup-python@v7
        with:
          python-version: '{python}'
      - run: jupyter lite build --contents {inhalt} --output-dir _site'''

print(workflow('content', '3.12'))""")
t('''Die Funktion `adresse(konto, repo)` soll die Adresse der veröffentlichten Seite zurückgeben (`https://<konto>.github.io/<repo>/`). Gib `adresse('musterschule', 'informatik-uebungen')` aus.''',
  body="""def adresse(konto, repo):
    return f'https://{konto}.github.io/{repo}/'

print(adresse('musterschule', 'informatik-uebungen'))""")
task('''Der Workflow-Text unten hat **kein** Recht zum Veröffentlichen: In `permissions` fehlt `pages: write`, die Prüfung gibt `pages: write fehlt` aus. Verbessere den Text (`text = text.replace(...)`), sodass nach der Zeile `contents: read` eine Zeile `  pages: write` steht und die Prüfung `Alles ok` ausgibt.''',
     zelle="""text = '''permissions:
  contents: read
  id-token: write
'''
fehlt = []
for recht in ['contents: read', 'pages: write', 'id-token: write']:
    if recht not in text:
        fehlt.append(recht)
if len(fehlt) == 0:
    print('Alles ok')
else:
    for recht in fehlt:
        print(recht, 'fehlt')""",
     solution="""text = '''permissions:
  contents: read
  id-token: write
'''
text = text.replace('  contents: read\\n', '  contents: read\\n  pages: write\\n')
fehlt = []
for recht in ['contents: read', 'pages: write', 'id-token: write']:
    if recht not in text:
        fehlt.append(recht)
if len(fehlt) == 0:
    print('Alles ok')
else:
    for recht in fehlt:
        print(recht, 'fehlt')""")

# ---------------------------------------------------------------- 6
sec('Veröffentlichen auf einem eigenen Webserver')
expl('''#### Die Seite ist nur ein Ordner

Auf einem eigenen Webserver (Schulserver, Webspace, Server beim Hoster) kommt einfach der Inhalt von `_site/` in ein Verzeichnis, das der Webserver ausliefert. Gebaut wird weiter bei dir (oder per Workflow):

```bash
jupyter lite build --contents content --output-dir _site
rsync -av --delete _site/ benutzer@server.example:/var/www/lite/       # Linux/macOS, nur geänderte Dateien
scp -r _site/* benutzer@server.example:/var/www/lite/                   # alternativ
```

Der Ordner `_site` enthält ca. 500 bis 800 Dateien, die man auch per FTP-Programm hochladen kann (Inhalt **von** `_site`, nicht den Ordner selbst).

**Die Seite funktioniert in jedem Unterverzeichnis**: Alle Links in der gebauten Seite sind relativ. Du kannst sie unter `https://schule.example/lite/` genauso betreiben wie unter einer eigenen (Sub-)Domain.''', None)
expl('''#### Was der Webserver können muss

- **HTTPS:** JupyterLite benutzt einen Service Worker und moderne Browserfunktionen, die nur in einem sicheren Kontext (HTTPS oder `localhost`) zuverlässig laufen. Betreibe die Seite deshalb mit HTTPS (z. B. mit einem Zertifikat von Let's Encrypt).
- **Richtige Dateitypen (MIME-Types):** `.js` als JavaScript, `.json` als JSON, `.wasm` als `application/wasm`. Die meisten Server wissen das. Bei Problemen die Typen in der Konfiguration ergänzen.
- **Komprimieren:** Die Dateien sind groß. Mit eingeschalteter Komprimierung (gzip oder brotli) für `js`, `json` und `wasm` lädt die Seite schneller.
- Der Server muss nur statische Dateien ausliefern. PHP, Python oder eine Datenbank braucht er nicht.

Eine Beispielkonfiguration für **nginx** (an deinen Server anpassen, hier nicht getestet):

```nginx
server {
    listen 443 ssl;
    server_name lite.schule.example;
    root /var/www/lite;
    index index.html;

    gzip on;
    gzip_types application/javascript text/javascript application/json application/wasm;

    location / {
        try_files $uri $uri/ =404;
    }
}
```

Bei **Apache** reicht meist eine `.htaccess` im Ordner (die Typen, falls nötig):

```apache
AddType application/wasm .wasm
AddType application/json .json
```

**Testen** kannst du mit dem Direktlink `https://lite.schule.example/notebooks/index.html?path=uebung_a.ipynb`. Öffne die Entwicklerwerkzeuge des Browsers (F12, Reiter *Netzwerk* und *Konsole*), falls etwas nicht lädt: Dort stehen fehlende Dateien (404) und blockierte Adressen.''', None)

predict("""from pathlib import Path

typen = {'.html': 'text/html', '.json': 'application/json', '.wasm': 'application/wasm'}
for datei in ['index.html', 'jupyter-lite.json', 'x.wasm', 'bild.png']:
    print(datei, typen.get(Path(datei).suffix, 'unbekannt'))""", erklaerung='''Für jede Datei wird die Endung (`suffix`) im Dictionary nachgeschlagen. `get` liefert den Typ oder, wenn die Endung fehlt, den Ersatzwert `unbekannt`. `.png` steht nicht im Dictionary.

```
index.html text/html
jupyter-lite.json application/json
x.wasm application/wasm
bild.png unbekannt
```''')
t('''Die Funktion `befehl(benutzer, server, ziel)` soll den **rsync-Befehl** zum Hochladen der Seite zurückgeben: `rsync -av --delete _site/ <benutzer>@<server>:<ziel>`. Gib `befehl('lehrerin', 'schule.example', '/var/www/lite/')` aus.''',
  body="""def befehl(benutzer, server, ziel):
    return f'rsync -av --delete _site/ {benutzer}@{server}:{ziel}'

print(befehl('lehrerin', 'schule.example', '/var/www/lite/'))""")
t('''Schreibe eine Funktion `nginx(domain, ordner)`, die eine kleine nginx-Konfiguration als Text zurückgibt (`server { ... }` mit `listen 443 ssl;`, `server_name <domain>;`, `root <ordner>;` und `index index.html;`, jeweils in einer eigenen Zeile mit 4 Leerzeichen Einrückung).
Schreibe den Text für `('lite.schule.example', '/var/www/lite')` in die Datei `projekt/nginx.conf`, lies sie ein und gib sie aus.''',
  body="""def nginx(domain, ordner):
    return f'''server {{
    listen 443 ssl;
    server_name {domain};
    root {ordner};
    index index.html;
}}
'''

with open('projekt/nginx.conf', 'w', encoding='utf-8') as f:
    f.write(nginx('lite.schule.example', '/var/www/lite'))

with open('projekt/nginx.conf', encoding='utf-8') as f:
    print(f.read(), end='')""")
t('''Eine gebaute Seite braucht mindestens diese Dateien: `index.html`, `jupyter-lite.json`, `service-worker.js`, `api/contents/all.json`. Prüfe das Beispiel-`projekt/_site` und gib für jede Datei `<datei>: ok` oder `<datei>: fehlt` aus.
Nutze `(ordner / datei).exists()`.''',
  given="""from pathlib import Path

site = Path('projekt/_site')
noetig = ['index.html', 'jupyter-lite.json', 'service-worker.js', 'api/contents/all.json']
""", body="""for datei in noetig:
    if (site / datei).exists():
        print(f'{datei}: ok')
    else:
        print(f'{datei}: fehlt')""")
t('''Prüfe das Beispiel-`projekt/_site` wie oben. Gib am Ende **eine** Zeile aus: `Seite vollständig`, wenn alle vier Dateien (`index.html`, `jupyter-lite.json`, `service-worker.js`, `api/contents/all.json`) da sind, sonst `Fehlende Dateien: <liste>` (die fehlenden, durch Komma und Leerzeichen getrennt, in der Reihenfolge der Prüfliste).''',
  given="""from pathlib import Path

site = Path('projekt/_site')
noetig = ['index.html', 'jupyter-lite.json', 'service-worker.js', 'api/contents/all.json']
""", body="""fehlt = []
for datei in noetig:
    if not (site / datei).exists():
        fehlt.append(datei)

if len(fehlt) == 0:
    print('Seite vollständig')
else:
    print('Fehlende Dateien:', ', '.join(fehlt))""")
t('''Die Seite liegt auf dem Server in einem **Unterverzeichnis**. Baue für die Notebooks `uebung_a.ipynb` und `uebung_b.ipynb` die Direktlinks zur Basis `https://schule.example/lite/` und gib sie aus, ein Link pro Zeile (`urljoin`).''',
  given="from urllib.parse import urljoin\n\nbasis = 'https://schule.example/lite/'\n",
  body="""for name in ['uebung_a.ipynb', 'uebung_b.ipynb']:
    print(urljoin(basis, 'notebooks/index.html?path=' + name))""")
t('''Berechne die ungefähre **Download-Größe**: Die Seite hat 21 MB. Mit Komprimierung sind es etwa ein Drittel. Gib `Etwa <zahl> MB` aus (Ergebnis auf ganze MB gerundet mit `round()`).''',
  given='groesse = 21\n', body="""print('Etwa', round(groesse / 3), 'MB')""")

# ---------------------------------------------------------------- 7
sec('Pflege, Updates und Fehlersuche')
expl('''#### Updates

- **Notebook ändern:** Datei in `content/` ersetzen, committen, pushen. Nach etwa einer Minute ist die Seite aktualisiert.
- **Lernende sehen die Änderung nicht?** Gespeichert wird im Browser. Wer ein Notebook schon bearbeitet hat, hat seine eigene Kopie. Ein privates Fenster oder im JupyterLite-Menü *Help → Clear Browser Data* zeigt die neue Fassung.
  Größere Änderungen am besten im Kurs **ansagen**.
- **JupyterLite aktualisieren:** Versionen in `requirements.txt` erhöhen, lokal bauen und ausprobieren, dann pushen. Beide Pakete (`jupyterlite-core`, `jupyterlite-pyodide-kernel`) gemeinsam, mit gleicher Version.
  Mit einem neuen Kernel kommt eine neue Pyodide-Version: Ausgaben, die von Python- oder Paketversionen abhängen, danach prüfen.
- **Das Github-Konto:** Wird das Repository gelöscht oder auf privat gestellt, verschwindet die Seite (je nach Tarif).

#### Fehlersuche

| Problem | Was prüfen |
|---|---|
| Workflow rot (Reiter *Actions*) | Log öffnen. Meist: Tippfehler in der YAML (Einrückung), `requirements.txt` nicht gefunden, falscher Ordnername in `--contents` |
| Veröffentlichen schlägt fehl | *Settings → Pages → Source* muss **GitHub Actions** sein; `pages: write` und `id-token: write` müssen in `permissions` stehen |
| Seite zeigt 404 | Adresse mit `/<repository>/` am Ende? Workflow schon durchgelaufen? |
| Notebook öffnet, aber der Kernel startet nicht | Entwicklerwerkzeuge (F12 → Konsole): Ist `cdn.jsdelivr.net` im Schulnetz gesperrt? |
| Build bricht ab mit `[jupyterlite-xeus] Either prefix or environment_file must be set` | `jupyterlite-xeus` ist installiert, aber es gibt keine `environment.yml`. Mit `pip uninstall jupyterlite-xeus` entfernen (reine Python-Seite) oder eine `environment.yml` anlegen |
| Notebook fehlt in der Seite | Liegt es **direkt** in `content/`? Wurde es committet? |
| Kernel startet, aber ein Paket fehlt | Gibt es das Paket für Pyodide? `%pip install` benötigt Internet |
| Alte Fassung im Browser | Siehe oben: Browserdaten löschen oder privates Fenster |''', None)

predict("""pruefungen = {'flach': True, 'versionen fest': False, 'workflow': True}
for name, ok in pruefungen.items():
    print(name, 'ok' if ok else 'PROBLEM')""", erklaerung='''Die Schleife läuft über Schlüssel und Wert. Der Ausdruck `'ok' if ok else 'PROBLEM'` gibt für `True` den Text `ok` und für `False` den Text `PROBLEM`.

```
flach ok
versionen fest PROBLEM
workflow ok
```''')
t('''Schreibe eine **Gesamtprüfung** für `projekt`. Sie gibt für jede der vier Prüfungen **eine Zeile** aus (`ok` oder `PROBLEM`), in dieser Reihenfolge:
1. `flach`: Alle Notebooks liegen direkt in `projekt/content` (keins in einem Unterordner).
2. `versionen`: In `projekt/requirements.txt` hat **jede** Zeile ein `==`.
3. `workflow`: In `projekt/.github/workflows/deploy.yml` kommen `pages: write` und `id-token: write` vor.
4. `readme`: Alle Notebooks direkt in `projekt/content` kommen in `projekt/README.md` vor.
Format: `<name>: ok` oder `<name>: PROBLEM`. Das Beispielprojekt hat **absichtlich** mehrere Probleme.''',
  given='from pathlib import Path\n', body="""def lies(pfad):
    with open(pfad, encoding='utf-8') as f:
        return f.read()

content = Path('projekt/content')

flach = True
for pfad in content.rglob('*.ipynb'):
    if pfad.parent != content:
        flach = False

versionen = True
for zeile in lies('projekt/requirements.txt').splitlines():
    if zeile.strip() != '' and '==' not in zeile:
        versionen = False

workflow_text = lies('projekt/.github/workflows/deploy.yml')
workflow = 'pages: write' in workflow_text and 'id-token: write' in workflow_text

readme = True
readme_text = lies('projekt/README.md')
for pfad in content.glob('*.ipynb'):
    if pfad.name not in readme_text:
        readme = False

ergebnisse = {'flach': flach, 'versionen': versionen, 'workflow': workflow, 'readme': readme}
for name, ok in ergebnisse.items():
    print(f'{name}: ' + ('ok' if ok else 'PROBLEM'))""")
t('''Mache aus der Prüfung eine **Funktion** `pruefe_workflow(pfad)`: Sie liest die Datei und gibt eine **Liste** der fehlenden Rechte zurück (aus `pages: write`, `id-token: write`, `contents: read`, in dieser Reihenfolge). Gib das Ergebnis für das Beispielprojekt aus (`[]`)
und für einen Text ohne Rechte, den du mit `pruefe_text('name: x')` prüfst (`['pages: write', 'id-token: write', 'contents: read']`).''',
  body="""def pruefe_text(text):
    fehlt = []
    for recht in ['pages: write', 'id-token: write', 'contents: read']:
        if recht not in text:
            fehlt.append(recht)
    return fehlt

def pruefe_workflow(pfad):
    with open(pfad, encoding='utf-8') as f:
        return pruefe_text(f.read())

print(pruefe_workflow('projekt/.github/workflows/deploy.yml'))
print(pruefe_text('name: x'))""")
t('''Erzeuge die **Checkliste** als Text. Für jeden Eintrag der Liste `schritte` soll eine Zeile `[ ] <nr>. <text>` entstehen (Nummerierung ab `1`, mit `enumerate(schritte, 1)`). Gib die Zeilen aus.''',
  given="schritte = ['Repository anlegen', 'Notebooks nach content/ legen', 'Workflow-Datei hinzufügen', 'Pages auf GitHub Actions stellen', 'Pushen und Actions prüfen']\n",
  body="""for nr, text in enumerate(schritte, 1):
    print(f'[ ] {nr}. {text}')""")
t('''Schreibe eine Funktion `neueste(versionen)`, die aus einer Liste von Versionstexten wie `'0.8.5'` die **höchste** zurückgibt. Vergleiche **als Zahlenliste** (nicht als Text: `'0.10.0'` ist neuer als `'0.9.0'`).
Gib `neueste(['0.8.5', '0.10.0', '0.9.2'])` aus.''',
  body="""def als_zahlen(text):
    zahlen = []
    for teil in text.split('.'):
        zahlen.append(int(teil))
    return zahlen

def neueste(versionen):
    beste = versionen[0]
    for v in versionen:
        if als_zahlen(v) > als_zahlen(beste):
            beste = v
    return beste

print(neueste(['0.8.5', '0.10.0', '0.9.2']))""")

# ---------------------------------------------------------------- 8
sec('Checkliste: dein eigenes Projekt von Null')
expl('''#### Von der leeren Ordnerstruktur zur veröffentlichten Seite

So legst du **dein eigenes** Projekt an (unabhängig vom Übungsprojekt oben):

1. **Ordner anlegen**, z. B. `informatik-uebungen`, und darin `content/`. Lege deine Notebooks **flach** in `content/` (ohne Unterordner), dazu Dateien, die sie öffnen.
2. **`requirements.txt`** mit den Versionen der beiden JupyterLite-Pakete (und `jupyter-server`).
3. **Lokal ausprobieren:** Umgebung anlegen, `pip install -r requirements.txt`, `jupyter lite build --contents content --output-dir _site`, `jupyter lite serve --output-dir _site`.
4. **`.gitignore`** mit `_site/` und `venv/`, damit weder die gebaute Seite noch die Umgebung ins Repository kommen.
5. **Workflow-Datei** `.github/workflows/deploy.yml` (Vorlage in Abschnitt 5).
6. **Repository auf GitHub anlegen**, Projekt pushen, unter *Settings → Pages* die Quelle **GitHub Actions** einstellen.
7. **Direktlinks** in die `README.md` oder auf die Kursseite eintragen (Abschnitt 3) und mit einem **privaten Fenster** testen.

Statt `github.io` kannst du die Seite auch auf einen eigenen Webserver legen (Abschnitt 6). Dann entfallen die Schritte 5 und 6.''', None)
t('''Lege mit Python ein **leeres Startprojekt** `mein_kurs` an, als Hilfe für die Schritte 1 bis 4 der Checkliste: die Ordner `mein_kurs/content` und `mein_kurs/.github/workflows`, die Datei `mein_kurs/requirements.txt` (mit den drei Zeilen `jupyterlite-core==0.8.6`, `jupyterlite-pyodide-kernel==0.8.6`, `jupyter-server==2.21.1`)
und die Datei `mein_kurs/.gitignore` (mit den Zeilen `_site/` und `venv/`). Gib danach alle Dateien (nicht Ordner) relativ zu `mein_kurs` aus, alphabetisch sortiert. (Der Ordner `.github/workflows` bleibt leer, deshalb steht darin keine Datei.)''',
  given='import os\nfrom pathlib import Path\n', body="""os.makedirs('mein_kurs/content', exist_ok=True)
os.makedirs('mein_kurs/.github/workflows', exist_ok=True)

with open('mein_kurs/requirements.txt', 'w', encoding='utf-8') as f:
    f.write('jupyterlite-core==0.8.6\\njupyterlite-pyodide-kernel==0.8.6\\njupyter-server==2.21.1\\n')
with open('mein_kurs/.gitignore', 'w', encoding='utf-8') as f:
    f.write('_site/\\nvenv/\\n')

ordner = Path('mein_kurs')
dateien = []
for pfad in ordner.rglob('*'):
    if pfad.is_file():
        dateien.append(pfad.relative_to(ordner).as_posix())
for datei in sorted(dateien):
    print(datei)""")

generate('jupyterlite_deployen', 'JupyterLite: Seite bauen und veröffentlichen', intro=INTRO, ordner='extern')
