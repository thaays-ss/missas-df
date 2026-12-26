"""IDs da Base de igrejas (planilha privada da Thays) aplicados ao site.

dados/ids.csv é a cópia pública do cadastro, sem contatos:
  592      paróquia (mesmo ID da Arquidiocese)
  592-01   capela ou local de missa que pertence à paróquia 592
  50001    comunidade ou casa que responde por si
  PEND-01  local que ainda não tem paróquia definida
Lá dentro o robô continua com os números internos; a troca é feita só no fim.
"""
import re
from pathlib import Path

import pandas as pd
from unidecode import unidecode

ARQ = Path(__file__).resolve().parent.parent / "dados" / "ids.csv"
VAZIAS = {"capela", "comunidade", "igreja", "nossa", "senhora", "sra", "n", "sao", "santa", "santo", "de", "da", "do", "das", "dos", "e", "a", "o", "no", "na", "cond", "condominio"}


def k(s):
    return re.sub(r"[^a-z0-9]+", " ", unidecode(str(s)).lower()).strip()


def pal(s):
    return set(k(s).split()) - VAZIAS


def carrega():
    return pd.read_csv(ARQ, dtype=str, keep_default_na=False)


def mapa(p, t, avisos):
    """{id interno: id da base}, pelo nome no site ("Nome — Bairro"); se o nome mudou, pelo número."""
    nome = {k(r.nome_no_site): r.id for r in t.itertuples() if r.nome_no_site}
    num = {r.id: r.id for r in t.itertuples()}
    num.update({a: r.id for r in t.itertuples() for a in r.ids_antigos.split()})
    m = {}
    for r in p.itertuples():
        b = r.bairro if isinstance(r.bairro, str) else ""
        i = str(int(r.paroquia_id))
        novo = nome.get(k(f"{r.paroquia} {b}")) or (None if 90000 < int(i) < 100000 else num.get(i))
        if novo is None:
            avisos.append(f"IDs: '{r.paroquia}' ({b}) não está em dados/ids.csv; ficou com o número {i}")
            novo = i
        m[r.paroquia_id] = novo
    rep = {x for x in m.values() if list(m.values()).count(x) > 1}
    if rep:
        raise SystemExit(f"IDs repetidos em dados/ids.csv: {sorted(rep)}. Site NÃO foi atualizado.")
    return m


def antigos(t):
    """{id antigo: id novo}, para os links já enviados continuarem abrindo."""
    return {a: r.id for r in t.itertuples() for a in r.ids_antigos.split()}


class Locais:
    """Acha o ID da capela a partir do texto do local ("Capela Sao Pio", "na Capela São Lucas")."""

    def __init__(self, t):
        self.f = {}
        for r in t.itertuples():
            if r.id != r.id_paroquia and r.id_paroquia:
                self.f.setdefault(r.id_paroquia, []).append((r.id, r.nivel, pal(re.sub(r"\(.*?\)", "", r.nome)), pal(r.nome)))

    def acha(self, pid, texto):
        s = k(texto)
        L = self.f.get(str(pid), [])
        if not L or not s or s.startswith("matriz"):
            return ""
        t = pal(texto)
        nota = lambda curto, todo: max(len(t & curto) / max(len(curto), 1), len(t & todo) / max(len(todo), 1), .5 if t <= todo else 0)
        notas = sorted(((nota(c, f), len(t & f), i) for i, _, c, f in L if t & f), reverse=True)
        if notas and notas[0][0] >= .5 and (len(notas) == 1 or notas[0][:2] > notas[1][:2]):
            return notas[0][2]
        caps = [i for i, n, _, _ in L if n == "Capela"]
        # "Capela", sem nome: só dá para saber se a paróquia tem uma capela só
        return caps[0] if len(caps) == 1 and not t and "capela" in s.split() else ""

    def na_obs(self, pid, obs):
        m = re.search(r"\b(?:na|no)\s+((?:Capela|Comunidade|Altiplano|Condom[ií]nio)[^·;|]*)", str(obs or ""), re.I)
        return self.acha(pid, m.group(1)) if m else ""
