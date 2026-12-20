"""Make the Kokoro lexicon cover every word we speak (Kokoro silently SKIPS words missing from its lexicon,
e.g. 'Europeans', 'explored', '15th'), and spell numbers out.  Used by gen_kokoro.py."""
import re
from num2words import num2words

EXTRA = {   # words the stock lexicon lacks that are not simple inflections (names)
    "felix": "f ˈ i l ɪ k s", "rio": "ɹ ˈ i o", "janeiro": "ʒ ə n ˈ ɛ ɹ o", "de": "d i", "joao": "ʒ w ˈ a ʊ",
    "mendelssohn": "m ˈ ɛ n d ə l s ə n", "pereira": "p ə ɹ ˈ ɛ ɹ ə", "souza": "s ˈ o z ə", "dindim": "d ˈ ɪ n d ɪ m",
}
VOICELESS = set("p t k f θ s ʃ".split())
SIBIL = ("s", "z", "ʃ", "ʒ", "ʤ", "ʧ")


def _derive(w, lex):
    def base(b): return lex.get(b)
    if w.endswith("'s") and base(w[:-2]):                      # man's, that's
        p = base(w[:-2]).split(); l = p[-1]
        return " ".join(p + (["ɪ", "z"] if l in SIBIL else ["s"] if l in VOICELESS else ["z"]))
    for suf in ("s",):
        if w.endswith(suf):
            b = base(w[:-1]) or (base(w[:-2]) if w.endswith("es") else None)
            if b:
                p = b.split(); l = p[-1]
                return " ".join(p + (["ɪ", "z"] if l in SIBIL else ["s"] if l in VOICELESS else ["z"]))
    for b_ in (w[:-2], w[:-1]):                                  # -ed / -d
        if w.endswith("ed") or w.endswith("d"):
            b = base(b_)
            if b and w.endswith("ed") or (b and w.endswith("d") and b_ == w[:-1]):
                p = b.split(); l = p[-1]
                return " ".join(p + (["ɪ", "d"] if l in ("t", "d") else ["t"] if l in VOICELESS else ["d"]))
    return None


def build_extra(lexicon_path, words, out_path):
    lex = {}
    for l in open(lexicon_path, encoding="utf-8"):
        p = l.rstrip("\n").split(" ", 1)
        if len(p) == 2: lex.setdefault(p[0], p[1])
    lines, missing = [], []
    for w in sorted({x.lower() for x in words}):
        if w in lex: continue
        ph = EXTRA.get(w) or _derive(w, lex)
        (lines if ph else missing).append(f"{w} {ph}" if ph else w)
    open(out_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return missing


def spell(text):
    """numbers -> words: 15th, 2,000, 1451, 1400s, 2011"""
    def year(n): return num2words(n, to="year")
    text = re.sub(r"(\d+)(st|nd|rd|th)\b", lambda m: num2words(int(m[1]), to="ordinal"), text)
    text = re.sub(r"\b(1[0-9]|20)(\d\d)s\b", lambda m: num2words(int(m[1] + m[2]) // 100, to="cardinal") + " hundreds" if m[2] == "00" else year(int(m[1] + m[2])) + "s", text)
    text = re.sub(r"\b\d{1,3}(,\d{3})+\b", lambda m: num2words(int(m[0].replace(",", ""))), text)
    text = re.sub(r"\b(1\d\d\d|20\d\d)\b", lambda m: year(int(m[0])), text)
    text = re.sub(r"\b\d+\b", lambda m: num2words(int(m[0])), text)
    return text.replace("-", " ")
