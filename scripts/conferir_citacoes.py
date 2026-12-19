#!/usr/bin/env python3
"""Confere, mecanicamente, se o que a peça põe ENTRE ASPAS existe nos autos.

Uso:
    conferir_citacoes.py PECA --autos PASTA_OU_ARQUIVOS... [--json] [--min 8]

Aceita .pdf (precisa do `pdftotext`, do pacote poppler), .docx, .txt e .md.
Só biblioteca padrão do Python (3.9+). Não usa rede.

Para cada trecho entre aspas da peça, diz:
    ✅ literal        o trecho existe nos autos (arquivo e página)
    ✏️ quase literal  existe trecho muito parecido: as aspas não são fiéis
    ❔ não localizado  não está nos autos fornecidos (lei, jurisprudência,
                      documento que faltou — ou citação inexistente)

Também lista as frases da peça com termos absolutos ("sequer", "jamais",
"único", "não menciona"…), que precisam de conferência humana na fonte.

O script acha o que é mecânico. Não avalia se a peça ATRIBUI a frase à parte
certa nem se a paráfrase é fiel: isso é trabalho da auditoria de fidelidade.
"""
from __future__ import annotations

import argparse
import difflib
import html
import json
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path

EXTENSOES = {".pdf", ".docx", ".txt", ".md"}
RETICENCIAS = re.compile(r"\s*(?:\[\s*(?:\.\.\.|…)\s*\]|\(\s*(?:\.\.\.|…)\s*\)|…|\.\.\.)\s*")
ASPAS = re.compile(r"“([^“”]{3,6000})”|\"([^\"\n]{3,1500})\"")
MARCA_PAGINA = re.compile(r"\[p[áa]g\.?\s*(\d+)\]", re.I)
ABSOLUTOS = re.compile(
    r"\b(sequer|jamais|nunca|nenhum[a]?s?|[úu]nic[oa]s?|expressamente|integralmente|literalmente|"
    r"palavra por palavra|transcrit[oa]s?|limita-se|se limita|n[ãa]o dedica|incontrovers[oa]s?|confess\w+|"
    r"n[ãa]o (?:menciona|impugn\w+|enfrent\w+|nega|contest\w+|aponta|indica))\b", re.I)


# ------------------------------------------------------------------ leitura

def ler_paginas(caminho: Path) -> list[tuple[str | None, str]]:
    """Devolve [(rótulo da página ou None, texto)]."""
    ext = caminho.suffix.lower()
    if ext == ".pdf":
        if not shutil.which("pdftotext"):
            sys.exit("ERRO: para ler PDF instale o poppler (pdftotext): `brew install poppler` ou `apt install poppler-utils`.")
        saida = subprocess.run(["pdftotext", "-enc", "UTF-8", str(caminho), "-"], capture_output=True, check=True)
        paginas = saida.stdout.decode("utf-8", "replace").split("\f")
        if paginas and not paginas[-1].strip():
            paginas.pop()
        return limpar_repetidas([(str(i), t) for i, t in enumerate(paginas, 1)])
    if ext == ".docx":
        with zipfile.ZipFile(caminho) as z:
            xml = z.read("word/document.xml").decode("utf-8", "replace")
        xml = re.sub(r"</w:p>|<w:br[^>]*/>", "\n", xml).replace("<w:tab/>", " ")
        return [(None, html.unescape(re.sub(r"<[^>]+>", "", xml)))]
    bruto = caminho.read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
    partes = MARCA_PAGINA.split(texto)  # [antes, n1, texto1, n2, texto2…]
    paginas = [(None, partes[0])] if partes[0].strip() else []
    paginas += [(partes[i], partes[i + 1]) for i in range(1, len(partes) - 1, 2)]
    return paginas or [(None, texto)]


def limpar_repetidas(paginas: list[tuple[str | None, str]], borda: int = 3) -> list[tuple[str | None, str]]:
    """Tira cabeçalhos, rodapés e numeração de página de um PDF: linhas que se repetem (a menos dos números)
    na maioria das páginas E que estão entre as primeiras ou as últimas linhas da página. O miolo não é tocado."""
    if len(paginas) < 3:
        return paginas

    def forma(linha: str) -> str:
        return re.sub(r"\d+", "#", linha.strip())

    def bordas(texto: str) -> list[int]:
        cheias = [i for i, l in enumerate(texto.splitlines()) if l.strip()]
        return cheias[:borda] + cheias[-borda:] if len(cheias) > 2 * borda else []

    conta = Counter()
    for _, texto in paginas:
        linhas = texto.splitlines()
        conta.update({forma(linhas[i]) for i in bordas(texto)})
    limite = max(3, int(len(paginas) * 0.6))
    repetidas = {l for l, c in conta.items() if c >= limite and len(l) < 140}
    saida = []
    for rotulo, texto in paginas:
        linhas = texto.splitlines()
        tirar = {i for i in bordas(texto) if forma(linhas[i]) in repetidas}
        saida.append((rotulo, "\n".join(l for i, l in enumerate(linhas) if i not in tirar)))
    return saida


# -------------------------------------------------------------- normalização

def _base(c: str) -> str:
    return "".join(x for x in unicodedata.normalize("NFKD", c) if not unicodedata.combining(x)).casefold()


class Texto:
    """Texto com índice para achar trechos ignorando caixa, acentos, pontuação e quebras de linha."""

    def __init__(self, nome: str, paginas: list[tuple[str | None, str]]):
        self.nome = nome
        self.bruto = ""
        self.limites: list[tuple[int, str | None]] = []  # (posição inicial no bruto, rótulo)
        for rotulo, texto in paginas:
            self.limites.append((len(self.bruto), rotulo))
            self.bruto += texto + "\n"
        esq, pos = [], []
        for i, c in enumerate(self.bruto):
            if c.isalnum():
                for b in _base(c):
                    esq.append(b)
                    pos.append(i)
        self.esqueleto = "".join(esq)
        self.pos = pos
        self.palavras = [(_esqueleto(m.group()), m.start(), m.end()) for m in re.finditer(r"[^\W_]+", self.bruto)]
        self._sm: difflib.SequenceMatcher | None = None

    def pagina(self, posicao: int) -> str | None:
        rotulo = None
        for ini, rot in self.limites:
            if ini > posicao:
                break
            rotulo = rot
        return rotulo

    def achar_literal(self, esq: str) -> int | None:
        i = self.esqueleto.find(esq)
        return self.pos[i] if i >= 0 else None

    def achar_parecido(self, palavras: list[str]) -> tuple[float, int, str] | None:
        if len(palavras) < 4 or not self.palavras:
            return None
        if self._sm is None:
            self._sm = difflib.SequenceMatcher(None, autojunk=False)
            self._sm.set_seq2([p[0] for p in self.palavras])
        self._sm.set_seq1(palavras)
        m = self._sm.find_longest_match(0, len(palavras), 0, len(self.palavras))
        if m.size == 0:
            return None
        # janela folgada em volta do maior trecho comum; mede quanto da citação aparece, em ordem, ali dentro
        n = len(palavras)
        ini = max(0, m.b - m.a - n)
        fim = min(len(self.palavras), m.b - m.a + 2 * n + 2)
        janela = [p[0] for p in self.palavras[ini:fim]]
        blocos = [b for b in difflib.SequenceMatcher(None, palavras, janela, autojunk=False).get_matching_blocks() if b.size]
        if not blocos:
            return None
        achadas = sum(b.size for b in blocos)
        pri, ult = ini + blocos[0].b, ini + blocos[-1].b + blocos[-1].size - 1
        extensao = ult - pri + 1
        if extensao > 2.5 * n + 2:
            return None
        nota = achadas / max(n, 1) * min(1.0, n / extensao) ** 0.25
        ctx_i, ctx_f = max(0, pri - 6), min(len(self.palavras) - 1, ult + 3)  # um pouco de contexto para o leitor
        trecho = "…" + re.sub(r"\s+", " ", self.bruto[self.palavras[ctx_i][1]:self.palavras[ctx_f][2]]) + "…"
        return nota, self.palavras[pri][1], trecho


def _esqueleto(texto: str) -> str:
    return "".join(_base(c) for c in texto if c.isalnum())


# ----------------------------------------------------------------- conferência

def extrair_citacoes(peca: Texto, minimo: int) -> list[dict]:
    citacoes = []
    for m in ASPAS.finditer(peca.bruto):
        texto = re.sub(r"\s+", " ", (m.group(1) or m.group(2))).strip()
        fragmentos = [f for f in RETICENCIAS.split(texto) if len(_esqueleto(f)) >= minimo]
        if fragmentos:
            citacoes.append({"pagina_peca": peca.pagina(m.start()), "texto": texto, "fragmentos": fragmentos})
    return citacoes


def conferir(citacoes: list[dict], fontes: list[Texto], limiar: float = 0.72) -> list[dict]:
    for c in citacoes:
        resultados = []
        for frag in c["fragmentos"]:
            esq = _esqueleto(frag)
            achados = []
            for f in fontes:
                p = f.achar_literal(esq)
                if p is not None:
                    achados.append({"arquivo": f.nome, "pagina": f.pagina(p)})
            if achados:
                resultados.append({"status": "literal", "onde": achados})
                continue
            melhor = None
            palavras = [_esqueleto(w) for w in re.findall(r"[^\W_]+", frag)]
            for f in fontes:
                r = f.achar_parecido(palavras)
                if r and (melhor is None or r[0] > melhor[0]):
                    melhor = (r[0], f.nome, f.pagina(r[1]), r[2])
            if melhor and melhor[0] >= limiar:
                resultados.append({"status": "quase", "semelhanca": round(melhor[0], 2),
                                   "onde": [{"arquivo": melhor[1], "pagina": melhor[2]}], "texto_da_fonte": melhor[3]})
            else:
                resultados.append({"status": "nao_localizado", "onde": []})
        ordem = {"nao_localizado": 0, "quase": 1, "literal": 2}
        pior = min(resultados, key=lambda r: ordem[r["status"]])
        c["status"] = pior["status"]
        c["onde"] = [o for r in resultados for o in r["onde"]][:3]
        c["texto_da_fonte"] = next((r.get("texto_da_fonte") for r in resultados if r["status"] == "quase"), None)
        c["semelhanca"] = next((r.get("semelhanca") for r in resultados if r["status"] == "quase"), None)
        c["em_parte"] = c["status"] == "nao_localizado" and any(r["status"] != "nao_localizado" for r in resultados)
        c["externa_provavel"] = c["status"] == "nao_localizado" and len(_esqueleto(c["texto"])) > 250
    return citacoes


ABREVIATURAS = re.compile(r"\b(arts?|n[ºo°]|id|p[áa]gs?|p|fls?|min|rel|des|dr|dra|sr|sra|exmo|inc|cf|v|j|ed|vol|cap|s\.a|ltda)\.", re.I)


def frases_absolutas(peca: Texto) -> list[dict]:
    """Frases com termos absolutos. Protege abreviaturas e números para não cortar a frase no lugar errado."""
    plano = peca.bruto.replace("\n", " ")
    protegido = ABREVIATURAS.sub(lambda m: m.group()[:-1] + "\u2024", plano)
    protegido = re.sub(r"(?<=\d)\.(?=\d)", "\u2024", protegido)
    saida = []
    for m in re.finditer(r"[^.!?]*[.!?]", protegido):
        frase = re.sub(r"\s+", " ", plano[m.start():m.end()]).strip()
        termos = sorted({t.group(1).lower() for t in ABSOLUTOS.finditer(frase)})
        if "parágrafo único" in frase.lower():
            termos = [t for t in termos if t != "único"]
        if termos and len(frase) > 30:
            inicio = m.start() + len(m.group()) - len(m.group().lstrip())  # primeira letra, não o espaço anterior
            saida.append({"pagina_peca": peca.pagina(inicio), "termos": termos, "frase": frase})
    return saida


# ----------------------------------------------------------------------- saída

def _onde(c: dict) -> str:
    return "; ".join(o["arquivo"] + (f", pág. {o['pagina']}" if o["pagina"] else "") for o in c["onde"]) or "—"


def _curto(texto: str, n: int = 110) -> str:
    texto = texto.replace("|", "/")
    return texto if len(texto) <= n else texto[: n - 1] + "…"


def relatorio(peca: Texto, citacoes: list[dict], absolutas: list[dict], fontes: list[Texto]) -> str:
    rot = {"literal": "✅ literal", "quase": "✏️ quase literal", "nao_localizado": "❔ não localizado"}
    cont = Counter(c["status"] for c in citacoes)
    linhas = [f"# Conferência de citações — {peca.nome}", "",
              f"Autos conferidos ({len(fontes)}): " + ", ".join(f.nome for f in fontes), "",
              f"**{len(citacoes)} trechos entre aspas:** {cont['literal']} literais · {cont['quase']} quase literais · "
              f"{cont['nao_localizado']} não localizados nos autos fornecidos.", ""]
    problemas = [c for c in citacoes if c["status"] != "literal"]
    if problemas:
        linhas += ["## Para corrigir ou conferir", "", "| Pág. da peça | Trecho entre aspas | Resultado | Onde | Texto da fonte |",
                   "|---|---|---|---|---|"]
        for c in sorted(problemas, key=lambda c: (c["status"] != "quase", c["externa_provavel"], len(c["texto"]))):
            obs = rot[c["status"]]
            if c["status"] == "quase":
                obs += f" ({int(c['semelhanca'] * 100)}%)"
            if c.get("em_parte"):
                obs += " (só parte do trecho foi achada)"
            if c["externa_provavel"]:
                obs += " — provável lei/jurisprudência: conferir na fonte oficial"
            linhas.append(f"| {c['pagina_peca'] or '?'} | “{_curto(c['texto'])}” | {obs} | {_onde(c)} | "
                          f"{_curto(c['texto_da_fonte'] or '—', 220)} |")
        linhas.append("")
    linhas += [f"## Literais ({cont['literal']})", ""]
    linhas += [f"- p. {c['pagina_peca'] or '?'}: “{_curto(c['texto'], 80)}” → {_onde(c)}" for c in citacoes if c["status"] == "literal"]
    if absolutas:
        linhas += ["", f"## Frases com termos absolutos ({len(absolutas)}) — conferir à mão na fonte", "",
                   "| Pág. | Termos | Frase |", "|---|---|---|"]
        linhas += [f"| {a['pagina_peca'] or '?'} | {', '.join(a['termos'])} | {_curto(a['frase'], 260)} |" for a in absolutas]
    linhas += ["", "_Conferência mecânica: ignora caixa, acentos, pontuação e quebras de linha. “Não localizado” não quer "
               "dizer falso: pode faltar o documento. A atribuição e as paráfrases dependem de leitura humana._"]
    return "\n".join(linhas)


def reunir(caminhos: list[str], ignorar: Path) -> list[Path]:
    arquivos = []
    for c in caminhos:
        p = Path(c)
        if p.is_dir():
            arquivos += sorted(x for x in p.rglob("*") if x.suffix.lower() in EXTENSOES and x.is_file())
        elif p.is_file():
            arquivos.append(p)
        else:
            sys.exit(f"ERRO: não achei {c}")
    return [a for a in arquivos if a.resolve() != ignorar.resolve()]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Confere os trechos entre aspas de uma peça contra os autos.")
    ap.add_argument("peca")
    ap.add_argument("--autos", nargs="+", required=True, help="arquivos ou pastas com as peças e documentos dos autos")
    ap.add_argument("--min", type=int, default=8, help="tamanho mínimo do trecho, em letras e números (padrão: 8)")
    ap.add_argument("--sem-absolutos", action="store_true", help="não listar frases com termos absolutos")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--estrito", action="store_true", help="sai com código 1 se houver trecho quase literal")
    a = ap.parse_args(argv)

    caminho = Path(a.peca)
    if not caminho.is_file():
        sys.exit(f"ERRO: não achei a peça {a.peca}")
    peca = Texto(caminho.name, ler_paginas(caminho))
    fontes = [Texto(p.name, ler_paginas(p)) for p in reunir(a.autos, caminho)]
    if not fontes:
        sys.exit("ERRO: nenhum arquivo de autos legível (.pdf, .docx, .txt, .md)")
    citacoes = conferir(extrair_citacoes(peca, a.min), fontes)
    absolutas = [] if a.sem_absolutos else frases_absolutas(peca)
    if a.json:
        print(json.dumps({"peca": peca.nome, "autos": [f.nome for f in fontes], "citacoes": citacoes,
                          "frases_absolutas": absolutas}, ensure_ascii=False, indent=2))
    else:
        print(relatorio(peca, citacoes, absolutas, fontes))
    return 1 if a.estrito and any(c["status"] == "quase" for c in citacoes) else 0


if __name__ == "__main__":
    sys.exit(main())
