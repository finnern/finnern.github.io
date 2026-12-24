# Baut das Liederbuch „Christmas Songs Sing- and Play-Along“ (eine HTML-Seite) aus den Lied-Dateien in lieder/*.md.
# Schreibt ein vollständiges HTML-Dokument (template.html enthält doctype, head usw.).
# Aufruf (im Ordner weihnacht/): python3 _quelle/build.py _quelle/lieder index.html
import html, re, sys, pathlib

SRC = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])

EVENT = "Weihnachtslieder & Christmas Songs zum Mitsingen und Mitspielen"

SETLIST = [
    ("we-wish-you-a-merry-christmas", None),
    ("alle-jahre-wieder", None),
    ("o-come-all-ye-faithful", None),
    ("schneefloeckchen", None),
    ("kommet-ihr-hirten", None),
    ("o-du-froehliche", None),
    ("oh-tannenbaum", None),
    ("es-schneielet", None),
    ("leise-rieselt-der-schnee", None),
    ("we-three-kings", None),
    ("weihnacht-will-es-wieder-werden", None),
    ("stille-nacht", None),
    ("fum-fum-fum", None),
    ("o-come-o-come-emmanuel", None),
    ("lo-how-a-rose", None),
    ("maria-durch-ein-dornwald-ging", None),
    ("transeamus", None),
    ("gaudete", None),
    ("jingle-bells", None),
    ("god-rest-ye-merry-gentlemen", None),
    ("i-saw-three-ships", None),
    ("come-thou-fount", None),
    ("o-holy-night", None),
    ("angels-we-have-heard-on-high", None),
]
OPTIONAL = []
# Geschützte Lieder: nur Verweis auf Text & Akkorde bei Ultimate Guitar
LINKS = [
    ("The Little Drummer Boy", "Katherine K. Davis (1941)", "https://tabs.ultimate-guitar.com/tab/misc-christmas/little-drummer-boy-chords-1196962"),
    ("Der kleine Trommler", "deutsche Fassung, Heintje", "https://www.guitartabsexplorer.com/heintje/der-kleine-trommler-chords"),
    ("Feliz Navidad", "José Feliciano (1970)", "https://tabs.ultimate-guitar.com/tab/misc-christmas/feliz-navidad-chords-442344", "Key G · Intro: G C D G (2×) · Verse: C D G (repeat) · Chorus: D G Em C D7 G (2×)"),
    ("Lametta", "Erdmöbel & Maren Eggert (2015)", "https://chordify.net/de/chords/erdmobel-maren-eggert-songs/lametta-chords", "Key D · Verse: D C D F#m Bm D G F# Em Bm Em A G Em A · Turn: F# Bm G A · Bridge: C Am F G F G · Ending: D Bm G D Em A G E A F# Bm G A"),
    ("Last Christmas", "Wham! (1984)", "https://tabs.ultimate-guitar.com/tab/wham/last-christmas-chords-281345", "Key C · whole song: C Am Dm G (repeat) · original recording in D: D Bm Em A"),
    ("Fairytale of New York", "The Pogues feat. Kirsty MacColl (1987)", "https://tabs.ultimate-guitar.com/tab/the-pogues/fairytale-of-new-york-chords-899715", "Capo 2, shapes in C · Piano verses: C F C G · Up-tempo: C G Am F C G C · Chorus: F C Am F C G · C F G C"),
    ("Baby, It's Cold Outside", "Frank Loesser (1944)", "https://tabs.ultimate-guitar.com/tab/misc-christmas/baby-its-cold-outside-chords-1427909", "Key C · Intro: C Am Dm G | C Eb Ab G · Verse A: C C/G C C/G Dm Dm/G Dm Dm/G C C/G C Gm C7 · Verse B: F F/C F F/C D/F# D G C A Dm G · Refrain: C C/G A D G7 C"),
]

CHORD = re.compile(r"\[(~?)([^\]]+)\]")
E = html.escape


def parse(path):
    raw = path.read_text(encoding="utf-8")
    title = re.search(r"^# (.+)$", raw, re.M).group(1).strip()
    head, _, rest = raw.partition("```")
    body = rest.split("```")[0].strip("\n")
    meta, einstieg, hinweis, link = "", "", "", None
    rufe_titel, rufe, bild = "", [], None
    for l in head.splitlines()[1:]:
        l = l.strip()
        if not l:
            continue
        if l.startswith("Einstieg:"):
            einstieg = l[9:].strip()
        elif l.startswith("Link:"):
            label, _, url = l[5:].rpartition("|")
            link = (label.strip() or url.strip(), url.strip())
        elif l.startswith("Bild:"):
            datei, _, alt = l[5:].partition("|")
            bild = (datei.strip(), alt.strip())
        elif l.startswith("Rufe:"):
            rufe_titel = l[5:].strip()
        elif l.startswith("Ruf:"):
            text, _, richtung = l[4:].partition("|")
            rufe.append((text.strip(), richtung.strip()))
        elif l.startswith("Hinweis:"):
            hinweis = l[8:].strip().replace("`", "")
        elif not meta:
            meta = l
    return dict(slug=path.stem, title=title, meta=meta, einstieg=einstieg,
                hinweis=hinweis, link=link, body=body, rufe_titel=rufe_titel, rufe=rufe, bild=bild,
                protected=("Text nicht im Liederbuch" in meta or "Text auf unserer Postkarte" in meta),
                postcard="Text auf unserer Postkarte" in meta)


def render_line(line):
    # Akkorde stehen im Text (wie in der .md-Datei), nicht darüber: spart Platz auf dem Handy.
    if not CHORD.sub("", line).strip():  # reine Akkordzeile
        chips = "".join(f'<b class="chip{" tl" if m.group(1) else ""}">{E(m.group(2))}</b>' for m in CHORD.finditer(line))
        return f'<div class="l crow">{chips}</div>'
    out, i = [], 0
    for m in CHORD.finditer(line):
        out.append(E(line[i:m.start()]))
        out.append(f'<b class="c{" tl" if m.group(1) else ""}">{E(m.group(2))}</b>')
        i = m.end()
    out.append(E(line[i:]))
    return f'<div class="l">{"".join(out)}</div>'


def render_body(song):
    blocks, cur = [], []
    for l in song["body"].splitlines():
        if l.strip() == "":
            if cur:
                blocks.append(cur)
            cur = []
        else:
            cur.append(l.rstrip())
    if cur:
        blocks.append(cur)
    # Refrain ausschreiben: ein Block nur mit „(Refrain)“ wiederholt den zuletzt definierten Refrain,
    # damit man beim Singen nicht zurückscrollen muss.
    refrain, expanded = None, []
    for b in blocks:
        s0 = b[0].strip()
        if "[" not in s0 and s0.endswith(":") and s0[:-1].strip().lower() == "refrain":
            refrain = b
        if refrain and len(b) == 1 and b[0].strip().lower() == "(refrain)":
            b = refrain
        expanded.append(b)
    blocks = expanded
    html_out = []
    for b in blocks:
        num, lab, lines = None, None, []
        for l in b:
            s = l.strip()
            if s.startswith("## "):
                html_out.append(f'<h4 class="grp">{E(s[3:])}</h4>')
            elif re.fullmatch(r"\d+\.", s):
                num = s[:-1]
            elif "[" not in s and s.endswith(":"):
                lab = s[:-1]
            elif re.fullmatch(r"\(.*\)", s):
                lines.append(f'<div class="cue">{E(s[1:-1])}</div>')
            elif ":" in s and "[" in s and s.index(":") < s.index("[") and not CHORD.sub("", s.split(":", 1)[1]).strip():
                l_lab, l_ch = s.split(":", 1)
                lines.append(f'<div class="prog"><span class="plab">{E(l_lab)}</span>{render_line(l_ch.strip())}</div>')
            else:
                lines.append(render_line(s))
        if not lines:
            continue
        cls = "st" + (" has-n" if num else "")
        head = f'<span class="vn">{num}</span>' if num else ""
        labh = f'<div class="lab">{E(lab)}</div>' if lab else ""
        html_out.append(f'<div class="{cls}">{head}{labh}{"".join(lines)}</div>')
    return "\n".join(html_out)


def chips(meta, protected):
    parts = [p.strip() for p in meta.split("·")]
    credit, key, tags = [], "", []
    for p in parts:
        if p.startswith("Key"):
            key = p
        elif p == "GEMA-pflichtig":
            tags.append(("gema", "GEMA"))
        elif p in ("Text nicht im Liederbuch", "Text auf unserer Postkarte"):
            continue
        elif p == "with permission":
            tags.append(("own", "with permission"))
        elif p == "mit Erlaubnis der Urheber":
            tags.append(("own", "mit Erlaubnis der Urheber"))
        elif p.startswith("public domain"):
            tags.append(("free", "public domain"))
            if "eigen" in p:
                tags.append(("own", "eigener Text"))
        elif p.startswith("Melodie gemeinfrei"):
            tags.append(("free", "Melodie gemeinfrei"))
            tags.append(("own", "eigener Text"))
        elif p == "neu im Programm":
            tags.append(("new", "neu"))
        elif p == "optional":
            tags.append(("opt", "optional"))
        else:
            credit.append(p)
    t = "".join(f'<span class="tag {k}">{E(v)}</span>' for k, v in tags)
    # Tonart mit Transponier-Knöpfen (nur sichtbar, wenn Akkorde eingeblendet sind)
    k = key[3:].strip() if key else ""
    t += (f'<span class="tp" data-key="{E(k)}">'
          '<button class="tpb" type="button" data-d="-1" aria-label="Transpose down a semitone">−</button>'
          f'<span class="tag key">Key <b class="tpk">{E(k) or "–"}</b><span class="tpo"></span></span>'
          '<button class="tpb" type="button" data-d="1" aria-label="Transpose up a semitone">+</button>'
          '<button class="tpb tpr" type="button" data-d="0" aria-label="Back to original key" hidden>↺</button></span>')
    return " · ".join(E(c) for c in credit), t


def render_song(song, nr):
    credit, tags = chips(song["meta"], song["protected"])
    steps = [s.strip() for s in song["einstieg"].split("·") if s.strip()]
    ein = "".join(f"<li>{E(s)}</li>" for s in steps)
    note = ""
    if song["postcard"]:
        note = '<p class="nolyr">Den Text findest du auf unserer Friedensstimmen-Postkarte.</p>'
        body = f'<div class="chords-only progs"><div class="plabel">Chords</div>{render_body(song)}</div>'
    elif song["protected"]:
        note = ('<p class="nolyr">Den Text findest du hier nicht, er ist urheberrechtlich geschützt. '
                'Den Refrain lernen wir vor Ort nach Gehör.</p>')
        body = f'<div class="chords-only progs"><div class="plabel">Chords</div>{render_body(song)}</div>'
    else:
        body = f'<div class="lyr">{render_body(song)}</div>'
    if song["link"]:
        note += (f'<p class="ext"><a href="{E(song["link"][1])}" target="_blank" rel="noopener">'
                 f'{E(song["link"][0])} ↗</a></p>')
    h = "Lighter chords were carried over from verse 1." if "[~X]" in song["hinweis"] else song["hinweis"]
    hint = f'<p class="hint chords-only">{E(h)}</p>' if h else ""
    bild = ""
    if song["bild"]:
        src, alt = song["bild"]
        bild = (f'<figure class="bild"><a href="{E(src)}" target="_blank" rel="noopener">'
                f'<img src="{E(src)}" alt="{E(alt)}" loading="lazy"></a></figure>')
    rufe = ""
    if song["rufe"]:
        items = "".join('<li><span class="rt">' + E(t) + '</span>'
                        + ('<span class="rr">' + E(r) + '</span>' if r else '') + '</li>'
                        for t, r in song["rufe"])
        rufe = (f'<div class="rufe"><div class="einl">Rufe{": " + E(song["rufe_titel"]) if song["rufe_titel"] else ""}</div>'
                f'<ol>{items}</ol></div>')
    return f'''<section class="song" id="{song["slug"]}">
  <header class="sh"><span class="nr">{nr}</span><div class="sht"><h3>{E(song["title"])}</h3>
  <p class="credit">{credit}</p><div class="tags">{tags}</div></div></header>
  {f'<div class="ein"><div class="einl">Getting started</div><ul>{ein}</ul></div>' if ein else ""}
  {note}{hint}{body}{rufe}{bild}
</section>'''


songs = {p.stem: parse(p) for p in sorted(SRC.glob("*.md"))}
toc, sections, n = [], [], 0
for slug, note in SETLIST:
    n += 1
    if slug == "__ruhe":
        toc.append(f'<li class="slot"><span class="tn">{n}</span><span class="tt">{E(note)}</span></li>')
        continue
    s = songs[slug]
    _, tags = chips(s["meta"], s["protected"])
    extra = f'<span class="tnote">{E(note)}</span>' if note else ""
    toc.append(f'<li data-slug="{slug}"><a href="#{slug}"><span class="tn">{n}</span><span class="tt">{E(s["title"])}</span>{extra}</a></li>')
    sections.append(render_song(s, n))
for slug in OPTIONAL:
    s = songs[slug]
    toc.append(f'<li class="opt"><a href="#{slug}"><span class="tn">+</span><span class="tt">{E(s["title"])}</span><span class="tnote">optional</span></a></li>')
    sections.append(render_song(s, "+"))

vortrag = "".join(f'<li><a href="{E(x[2])}" target="_blank" rel="noopener">{E(x[0])} ↗</a> <em>{E(x[1])}</em>'
                  + (f'<br><span class="linkchords">{E(x[3])}</span>' if len(x) > 3 else '') + '</li>' for x in LINKS)

tpl = (pathlib.Path(__file__).parent / "template.html").read_text(encoding="utf-8")
page = (tpl.replace("{{EVENT}}", E(EVENT))
           .replace("{{TOC}}", "\n".join(toc))
           .replace("{{SONGS}}", "\n".join(sections))
           .replace("{{VORTRAG}}", vortrag))
OUT.write_text(page, encoding="utf-8")
print(f"{len(sections)} Lieder → {OUT}")
