#!/usr/bin/env python3
"""Einmaliger Import der freien Lieder aus dem Google Doc „Sea Shanties + Irish Songs“.

Aufruf: python3 _quelle/import_doc.py EXPORT.txt
EXPORT.txt = Google Doc als Text (Datei > Herunterladen > Nur-Text).
Schreibt _quelle/lieder/*.md. Nur Struktur wird umgebaut (Akkorde über dem Text
werden in den Text gesetzt, wiederholte Refrains zu „(Refrain)“); der Text bleibt wie im Doc.
"""
import difflib, pathlib, re, sys

LIEDER = pathlib.Path(__file__).parent / "lieder"
CH = r"[A-H](?:#|b)?(?:m|maj|min|dim|aug|sus)?\d*(?:/[A-H](?:#|b)?)?"
CHORDLINE = re.compile(rf"^\s*(?:{CH}\s*)+$")

# slug, Titelzeile im Doc (Anfang), Titel, Kopfzeile
SONGS = [
    ("drunken-sailor", "What shall we do with the drunken Sailor", "What Shall We Do with the Drunken Sailor", "Traditional (Shanty)"),
    ("leaving-of-liverpool", "The Leaving Of Liverpool", "The Leaving of Liverpool", "Traditional (Shanty), bekannt durch The Pogues"),
    ("muirshin-durkin", "Muirshin Durkin", "Muirshin Durkin", "Traditional (Irland), bekannt durch The Pogues"),
    ("wild-rover", "The wild rover", "The Wild Rover", "Traditional (Irland), bekannt durch The Dubliners"),
    ("molly-malone", "Molly Malone", "Molly Malone", "Traditional (Dublin)"),
    ("wellerman", "Wellermann", "Wellerman", "Traditional (Neuseeland, um 1860)"),
    ("im-a-man-you-dont-meet-every-day", "I’m a Man You Don’t Meet Every Day", "I'm a Man You Don't Meet Every Day", "Traditional (Schottland)"),
    ("whiskey-in-the-jar", "Whiskey in the Jar", "Whiskey in the Jar", "Traditional (Irland)"),
    ("auld-lang-syne", "Auld Lang Syne", "Auld Lang Syne", "Text: Robert Burns (1788) · Melodie: Traditional (Schottland)"),
]
SKIP = {"up", "2x"}


def merge(chords, lyric):
    """Akkordzeile über Textzeile -> Akkorde in den Text setzen.
    Das Doc hat Proportionalschrift, die Spalten stimmen nur ungefähr: Positionen werden
    auf die Textlänge skaliert und auf den nächsten Wortanfang gesetzt."""
    pos = [(m.start(), m.group()) for m in re.finditer(r"\S+", chords)]
    lyric = lyric.strip()
    starts = [m.start() for m in re.finditer(r"\S+", lyric)] or [0]
    letzte = pos[-1][0]
    faktor = min(1.0, (len(lyric) - 1) / letzte) if letzte else 1.0
    ziel = []
    for p, c in pos:
        q = p * faktor
        w = min(starts, key=lambda st: abs(st - q))
        ziel.append((w, c))
    out = lyric
    for w, c in sorted(ziel, key=lambda x: x[0], reverse=True):
        out = out[:w] + f"[{c}]" + out[w:]
    return re.sub(r"\]\[", "] [", out)


def norm(block):
    t = " ".join(re.sub(r"\[[^\]]*\]", "", l) for l in block)
    return re.sub(r"[^a-z]", "", t.lower())


def tonart(lines):
    m = re.search(r"\[([A-H][#b]?m?)", "\n".join(lines))
    return m.group(1) if m else "?"


def bloecke(raw):
    out, cur, flag = [], [], {}
    i = 0
    while i < len(raw):
        l = raw[i].replace("\t", "    ").rstrip()
        s = l.strip()
        nxt = raw[i + 1].replace("\t", "    ").rstrip() if i + 1 < len(raw) else ""
        if not s or s.startswith("____") or s == "--" or re.fullmatch(r"Verse \d+", s):
            if cur:
                out.append(cur)
            cur = []
        elif s.lower() in SKIP:
            if s.lower() == "2x":
                if cur:
                    out.append(cur)
                cur = ["@ZWEI"]
        elif re.fullmatch(r"(Chorus|Refrain):?\s*(2x)?", s, re.I):
            if cur:
                out.append(cur)
            cur = ["@REFRAIN2" if "2x" in s.lower() else "@REFRAIN"]
        elif s.lower().startswith("slowing"):
            cur.append("(Letzte Zeile langsamer)")
        elif CHORDLINE.match(l) and nxt.strip() and not CHORDLINE.match(nxt):
            cur.append(merge(l, nxt))
            i += 1
        elif CHORDLINE.match(l):
            cur.append(" ".join(f"[{c}]" for c in s.split()))
        else:
            m = re.match(r"^(\d+)\.\s+(.*)$", s)
            if m:  # „2.  Put him in …“ = eigene Kurzstrophe
                if cur:
                    out.append(cur)
                out.append([f"@NR{m.group(1)}", m.group(2)])
                cur = []
            else:
                rep = s.startswith("|:")
                s = s.replace("|:", "").replace(":|", "").strip()
                s = re.sub(r"\[([a-h])", lambda m: "[" + m.group(1).upper(), s)
                s = re.sub(r"(\S)\[([^\]]+)\]\s+(?=\S)", r"\1 [\2]", s)  # „In[C] Dublin“ -> „In [C]Dublin“
                s = re.sub(r"\]\s+(?=[A-Za-z'\"’])", "]", s)  # „[C] As“ -> „[C]As“
                s = re.sub(r"\s{2,}", " ", s)
                if rep:
                    if cur:
                        out.append(cur)
                    cur = ["@ZWEI"]
                cur.append(s)
        if flag.get("2x") and cur and cur[0] != "@X2":
            pass
        i += 1
    if cur:
        out.append(cur)
    return out, flag


def md(slug, title, meta, raw):
    roh, _ = bloecke(raw)
    blocks = []
    for b in roh:
        if blocks and blocks[-1] in (["@REFRAIN"], ["@REFRAIN2"], ["@ZWEI"]):
            b = blocks.pop() + b
        blocks.append(b)
    zweifach = set()
    for i, b in enumerate(blocks):
        while b and b[0] == "@ZWEI" or (len(b) > 1 and b[1] == "@ZWEI"):
            b.remove("@ZWEI")
            zweifach.add(i)
    # Wiederholungsmarken „2x“ und „|:“ liegen im Rohtext; einfach erneut suchen
    roh = "\n".join(raw)
    refrain = None
    for b in blocks:
        if b[0] in ("@REFRAIN", "@REFRAIN2") and len(b) > 1:
            refrain = norm(b[1:])
            break
    if slug == "drunken-sailor":  # Refrain „Hooray, and up she rises“ ist nicht beschriftet
        refrain = norm(blocks[1])
    if refrain is None:  # Refrain = Block, der mehrfach vorkommt
        cnt = {}
        for b in blocks:
            cnt[norm(b)] = cnt.get(norm(b), 0) + 1
        mehr = [k for k, v in cnt.items() if v > 1 and k]
        refrain = mehr[0] if mehr else None
    teile, nr, gesehen = [], 0, False
    for i, b in enumerate(blocks):
        zwei = b[0] == "@REFRAIN2" or i in zweifach
        if b[0] in ("@REFRAIN", "@REFRAIN2"):
            b = b[1:]
            if not b:
                teile.append("(Refrain 2×)" if zwei else "(Refrain)")
                continue
        if b[0].startswith("@NR"):
            nr = int(b[0][3:])
            teile.append(f"{nr}.\n" + "\n".join(b[1:]))
            continue
        ist_ref = refrain and difflib.SequenceMatcher(None, norm(b), refrain).ratio() > 0.9
        if ist_ref and gesehen:
            teile.append("(Refrain 2×)" if zwei else "(Refrain)")
            continue
        if ist_ref:
            gesehen = True
            teile.append("Refrain:\n" + "\n".join(b))
        elif all(re.fullmatch(r"(?i)da(-da)*", l) for l in b) or b[0].startswith("("):
            teile.append("\n".join(b))
        else:
            nr += 1
            teile.append(f"{nr}.\n" + "\n".join(b))
    # aufeinanderfolgende Refrain-Hinweise zusammenfassen
    zus = []
    for t in teile:
        if zus and zus[-1].startswith("(Refrain") and t.startswith("(Refrain"):
            zus[-1] = "(Refrain 2×)"
        else:
            zus.append(t)
    body = "\n\n".join(zus)
    key = tonart(body.splitlines())
    return f"# {title}\n\n{meta} · Tonart {key} · gemeinfrei\n\n```\n{body}\n```\n"


def main():
    L = [l.rstrip("\r\n").lstrip("﻿") for l in open(sys.argv[1], encoding="utf-8")]
    titel_idx = []
    for slug, start, title, meta in SONGS:
        idx = next(i for i, l in enumerate(L) if i >= 16 and l.strip().startswith(start))
        titel_idx.append(idx)
    alle_titel = sorted({i for i, l in enumerate(L) if i >= 16 and re.match(
        r"^\s*(The Leaving|Muirshin|\s*The wild|Molly Malone|Sloop John|Mariner|Wellermann|\s*La Paloma|I’m a Man|Whiskey in|Dirty Old|\s*Uebers|Auld Lang|Nehmt Abschied|Gute Nacht|On Raglan)", l)})
    LIEDER.mkdir(exist_ok=True)
    for (slug, start, title, meta), a in zip(SONGS, titel_idx):
        e = next((t for t in alle_titel if t > a), len(L))
        (LIEDER / f"{slug}.md").write_text(md(slug, title, meta, L[a + 1:e]), encoding="utf-8")
        print(slug, a + 1, e)


main()
