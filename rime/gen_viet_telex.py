#!/usr/bin/env python3
"""Generate viet_telex.dict.yaml: Vietnamese syllables keyed by Telex codes.

Every syllable is built from onset + rhyme + tone using standard quốc ngữ
spelling rules (c/k/qu, g/gh, ng/ngh, gi, i/y), and written out with the
Telex spellings Bamboo accepts, e.g. for "người":

    người  nguwowif    tone at the end
    người  nguwowfi    tone anywhere after the first vowel
    người  nguowif     uow for ươ
    người  ngwowif     lone w for ư
    người  nguoiwf     w typed after the rest of the syllable
    được   duowcjd     d typed late for đ

Usage: gen_viet_telex.py [--old-style] > viet_telex.dict.yaml

--old-style puts the tone of open oa/oe/uy on the first vowel (hòa,
thủy) instead of the second (hoà, thuỷ).
"""

import itertools
import sys
import unicodedata

ONSETS = ["", "b", "c", "ch", "d", "đ", "g", "gh", "gi", "h", "k", "kh", "l",
          "m", "n", "ng", "ngh", "nh", "p", "ph", "qu", "r", "s", "t", "th",
          "tr", "v", "x"]

PLAIN = """a ai ao au ay am an ang anh ap at ac ach
ăm ăn ăng ăp ăt ăc  âu ây âm ân âng âp ât âc
e eo em en eng ep et ec  ê êu êm ên ênh êp êt êch
i ia iu im in inh ip it ich  iêu iêm iên iêng iêp iêt iêc
y yêu yêm yên yêt
o oi om on ong op ot oc oong ooc  ô ôi ôm ôn ông ôp ôt ôc
ơ ơi ơm ơn ơp ơt
u ua ui um un ung up ut uc  uôi uôm uôn uông uôt uôc
ư ưa ưi ưu ưm ưn ưng ưt ưc  ươi ươu ươm ươn ương ươp ươt ươc""".split()

GLIDE = """oa oai oay oan oang oanh oap oat oac oach oăm oăn oăng oăt oăc
oe oeo oen oet uê uênh uêch uân uâng uât uây uơ
uy uya uyu uyn uynh uyt uych uyp uyên uyêt""".split()

VOWELS = set("aăâeêioôơuưy")
HAT = set("ăâêôơư")
STOPS = ("p", "t", "c", "ch")
FRONT = ("i", "e", "ê", "y")  # take k / gh / ngh
# Tone letter → combining mark. "" is ngang (no mark).
TONES = {"": "", "s": "́", "f": "̀", "r": "̉",
         "x": "̃", "j": "̣"}
TELEX = {"đ": "dd", "â": "aa", "ă": "aw", "ê": "ee", "ô": "oo", "ơ": "ow",
         "ư": "uw"}


def syllables():
    """Yield (onset, rhyme) pairs that follow quốc ngữ spelling."""
    for onset, rhyme in itertools.product(ONSETS, PLAIN + GLIDE):
        glide = rhyme in GLIDE
        front = rhyme.startswith(FRONT)
        if rhyme.startswith("y") and rhyme != "y" and onset not in ("", "qu"):
            continue  # yê- only stands alone (yên) or after qu (quyên)
        if onset == "" and rhyme.startswith("iê"):
            continue  # written yê- (yêu, yên)
        if onset in ("c", "k"):
            if glide or (onset == "k") != front:
                continue
        if onset in ("g", "ng", "gh", "ngh"):
            if onset.endswith("h") != front:
                continue
        if onset == "qu":
            # qu already carries the u glide; i is spelled y (quy, quyên).
            if glide or rhyme.startswith(("o", "ô", "ơ", "u", "ư")):
                continue
            if rhyme.startswith("i"):
                rhyme = "y" + rhyme[1:]
        if onset == "gi" and rhyme.startswith("i"):
            if rhyme in ("ia", "iu"):
                continue  # same letters as gi + a / gi + u (già, giũ)
            onset = "g"  # gi + i → gì, gìn, giếng
        yield onset, rhyme


def mark_index(rhyme: str, old_style: bool) -> int:
    vs = [i for i, ch in enumerate(rhyme) if ch in VOWELS]
    hats = [i for i in vs if rhyme[i] in HAT]
    if hats:
        return hats[-1]
    if vs[-1] != len(rhyme) - 1:  # closed by a consonant
        return vs[-1]
    if len(vs) == 3:
        return vs[1]
    if len(vs) == 2:
        pair = rhyme[vs[0]] + rhyme[vs[1]]
        if pair in ("oa", "oe", "uy") and not old_style:
            return vs[1]
        return vs[0]
    return vs[0]


def telex(s: str) -> str:
    return "".join(TELEX.get(ch, ch) for ch in s)


def codes(onset: str, rhyme: str, tone: str) -> set:
    """All Telex spellings of one toned syllable."""
    vs = [i for i, ch in enumerate(rhyme) if ch in VOWELS]
    head = telex(onset)
    # The tone letter may follow any vowel or come at the very end, like
    # Bamboo's free tone marking (hofa and hoaf both give hoà).
    spots = {i + 1 for i in vs} | {len(rhyme)}
    bases = set()
    for cut in spots:
        bases.add(head + telex(rhyme[:cut]) + tone + telex(rhyme[cut:]))
    out = set(bases)
    for b in bases:
        out.add(b.replace("uwow", "uow"))
        if "uw" in b:
            out.add(b.replace("uw", "w"))  # lone w = ư (tw → tư)
    # w typed after the rest of the syllable: tuongw → tương.
    plain = head + telex(rhyme)
    if "w" in plain:
        stripped = plain.replace("w", "")
        out.add(stripped + "w" + tone)
        out.add(stripped + tone + "w")
    # đ typed late: did → đi, dif d → đì.
    for c in list(out):
        if c.startswith("dd"):
            rest = c[1:]
            if tone and rest.endswith(tone):
                out.add(rest[: -len(tone)] + "d" + tone)
            out.add(rest + "d")
    return {c for c in out if c}


def main() -> None:
    old_style = "--old-style" in sys.argv
    seen = {}
    for onset, rhyme in syllables():
        closed_stop = rhyme.endswith(STOPS)
        mark = mark_index(rhyme, old_style)
        for tone, combining in TONES.items():
            if closed_stop and tone not in ("s", "j"):
                continue
            text = onset + unicodedata.normalize(
                "NFC", rhyme[: mark + 1] + combining + rhyme[mark + 1:])
            # oong/ooc (boong, soóc) share codes with ô (voong → vông);
            # rank them second, as Bamboo picks ô.
            weight = 1 if rhyme in ("oong", "ooc") else 2
            for code in codes(onset, rhyme, tone):
                for t, c in ((text, code), (text[0].upper() + text[1:],
                                            code[0].upper() + code[1:])):
                    seen.setdefault((t, c), weight)

    out = sys.stdout
    out.write(
        "# Rime dictionary\n# encoding: utf-8\n#\n"
        "# Generated by gen_viet_telex.py. Do not edit by hand.\n\n"
        "---\nname: viet_telex\nversion: \"0.1\"\nsort: by_weight\n"
        "use_preset_vocabulary: false\n...\n\n"
    )
    for (text, code), weight in sorted(seen.items()):
        out.write(f"{text}\t{code}\t{weight}\n")


if __name__ == "__main__":
    main()
