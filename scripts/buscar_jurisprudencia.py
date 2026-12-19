#!/usr/bin/env python3
"""Busca e confere jurisprudência em fontes OFICIAIS com acesso programático.

Só biblioteca padrão do Python (3.9+). Fala apenas com dois endereços:

  - api-publica.datajud.cnj.jus.br  (API Pública do DataJud, CNJ)
  - dadosabertos.web.stj.jus.br     (Portal de Dados Abertos do STJ, licença CC-BY)

Subcomandos:

  processo   confere se um número de processo existe (DataJud): classe, órgão
             julgador, datas e últimos movimentos. Valida o dígito verificador.
  stj        pesquisa termos nas ementas dos espelhos de acórdãos do STJ e
             ordena por força do precedente e data.
  temas      pesquisa precedentes qualificados do STJ (repetitivos, IAC, etc.).
  autoteste  testa o acesso às fontes a partir desta máquina.

Este script NÃO raspa as páginas de pesquisa dos tribunais (SCON, portal do STF,
sites dos TJs): elas têm proteção contra robôs, e o STJ publica os mesmos
acórdãos em formato aberto. Para o que não está nestas duas fontes, a skill usa
a pesquisa na web restrita aos domínios de `lib/fontes-confiaveis.md`.

O resultado é um ponto de partida: o teor do julgado (ementa, tese, valores)
deve ser lido no inteiro teor, no site do tribunal, antes de citar.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VERSAO = "2.0.0"
UA = f"redator-adversarial-plus/{VERSAO} (pesquisa de jurisprudencia; biblioteca padrao)"

DATAJUD_BASE = "https://api-publica.datajud.cnj.jus.br"
# Chave PÚBLICA, divulgada pelo CNJ para qualquer usuário (não é segredo). O CNJ
# pode trocá-la: a chave vigente fica em https://datajud-wiki.cnj.jus.br/api-publica/acesso
# Para usar outra, defina a variável de ambiente DATAJUD_API_KEY.
DATAJUD_CHAVE_PUBLICA = "cDZHYzlZa0JadVREZDJCendQbXY6SkJlTzNjLV9TRENyQk1RdnFKZGRQdw=="
DATAJUD_WIKI = "https://datajud-wiki.cnj.jus.br/api-publica/acesso"

STJ_BASE = "https://dadosabertos.web.stj.jus.br"
HOSTS_PERMITIDOS = {"api-publica.datajud.cnj.jus.br", "dadosabertos.web.stj.jus.br"}

# Conjuntos "Espelhos de acórdãos" do portal do STJ (slug -> órgão, peso).
# Peso = força persuasiva do órgão dentro do STJ (Corte Especial > Seção > Turma).
STJ_ORGAOS = {
    "corte-especial": ("espelhos-de-acordaos-corte-especial", "Corte Especial", 3),
    "primeira-secao": ("espelhos-de-acordaos-primeira-secao", "Primeira Seção", 2),
    "segunda-secao": ("espelhos-de-acordaos-segunda-secao", "Segunda Seção", 2),
    "terceira-secao": ("espelhos-de-acordaos-terceira-secao", "Terceira Seção", 2),
    "primeira-turma": ("espelhos-de-acordaos-primeira-turma", "Primeira Turma", 1),
    "segunda-turma": ("espelhos-de-acordaos-segunda-turma", "Segunda Turma", 1),
    "terceira-turma": ("espelhos-de-acordaos-terceira-turma", "Terceira Turma", 1),
    "quarta-turma": ("espelhos-de-acordaos-quarta-turma", "Quarta Turma", 1),
    "quinta-turma": ("espelhos-de-acordaos-quinta-turma", "Quinta Turma", 1),
    "sexta-turma": ("espelhos-de-acordaos-sexta-turma", "Sexta Turma", 1),
}
STJ_AREAS = {
    "privado": ["corte-especial", "segunda-secao", "terceira-turma", "quarta-turma"],
    "publico": ["corte-especial", "primeira-secao", "primeira-turma", "segunda-turma"],
    "penal": ["corte-especial", "terceira-secao", "quinta-turma", "sexta-turma"],
    "todas": list(STJ_ORGAOS),
}
STJ_TEMAS_SLUG = "precedentes-qualificados"

# Segmento "J.TR" do número único (Resolução CNJ 65/2008) -> alias do DataJud.
UF_POR_TR = {
    "01": "ac", "02": "al", "03": "ap", "04": "am", "05": "ba", "06": "ce", "07": "df",
    "08": "es", "09": "go", "10": "ma", "11": "mt", "12": "ms", "13": "mg", "14": "pa",
    "15": "pb", "16": "pr", "17": "pe", "18": "pi", "19": "rj", "20": "rn", "21": "rs",
    "22": "ro", "23": "rr", "24": "sc", "25": "se", "26": "sp", "27": "to",
}


class ErroFonte(Exception):
    """Falha ao falar com uma fonte (rede, chave, formato inesperado)."""


# --------------------------------------------------------------------------- util

def sem_acento(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c)).casefold()


def pasta_cache(arg: str | None = None) -> Path:
    base = arg or os.environ.get("REDATOR_CACHE") or (Path.home() / ".cache" / "redator-adversarial-plus")
    p = Path(base)
    p.mkdir(parents=True, exist_ok=True)
    return p


def http(url: str, dados: bytes | None = None, cabecalhos: dict | None = None, timeout: int = 90) -> bytes:
    """GET/POST só para os hosts oficiais permitidos. Levanta ErroFonte com mensagem clara."""
    partes = urllib.parse.urlsplit(url)
    if partes.scheme != "https" or partes.hostname not in HOSTS_PERMITIDOS:
        raise ErroFonte(f"endereço fora das fontes oficiais permitidas: {url}")
    req = urllib.request.Request(url, data=dados, headers={"User-Agent": UA, "Accept": "*/*", **(cabecalhos or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise ErroFonte(f"HTTP {e.code} em {partes.hostname}{partes.path}") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        motivo = getattr(e, "reason", e)
        raise ErroFonte(f"sem acesso a {partes.hostname} ({motivo})") from e


def data_br(valor) -> str:
    """Aceita AAAAMMDD, AAAAMMDDhhmmss ou ISO e devolve DD/MM/AAAA ('' se não entender)."""
    s = str(valor or "").strip()
    m = re.match(r"^(\d{4})-?(\d{2})-?(\d{2})", s)
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else ""


def data_iso(valor) -> str:
    s = str(valor or "").strip()
    m = re.match(r"^(\d{4})-?(\d{2})-?(\d{2})", s)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""


def milhar(numero: str) -> str:
    d = re.sub(r"\D", "", str(numero or ""))
    return f"{int(d):,}".replace(",", ".") if d else str(numero or "")


def nome_proprio(texto: str) -> str:
    miudas = {"de", "da", "do", "das", "dos", "e"}
    palavras = [p.capitalize() if p.lower() not in miudas else p.lower() for p in (texto or "").split()]
    return " ".join(palavras)


# --------------------------------------------------------------- número único CNJ

def analisar_numero_cnj(texto: str) -> dict:
    """Valida o número único (NNNNNNN-DD.AAAA.J.TR.OOOO) e aponta o tribunal no DataJud."""
    d = re.sub(r"\D", "", texto or "")
    if len(d) != 20:
        raise ValueError(f"número único deve ter 20 dígitos; recebi {len(d)} em '{texto}'")
    n, dd, aaaa, j, tr, oooo = d[:7], d[7:9], d[9:13], d[13], d[14:16], d[16:]
    dv = 98 - (int(n + aaaa + j + tr + oooo + "00") % 97)
    alias = None
    if j == "8":
        uf = UF_POR_TR.get(tr)
        alias = "tjdft" if uf == "df" else (f"tj{uf}" if uf else None)
    elif j == "4" and tr != "00":
        alias = f"trf{int(tr)}"
    elif j == "5":
        alias = "tst" if tr == "00" else f"trt{int(tr)}"
    elif j == "6":
        alias = "tse" if tr == "00" else (f"tre-{UF_POR_TR[tr]}" if tr in UF_POR_TR else None)
    elif j == "3":
        alias = "stj"
    elif j == "7":
        alias = "stm"
    elif j == "9":
        alias = {"13": "tjmmg", "21": "tjmrs", "26": "tjmsp"}.get(tr)
    return {
        "digitos": d,
        "formatado": f"{n}-{dd}.{aaaa}.{j}.{tr}.{oooo}",
        "ano": aaaa,
        "dv_informado": dd,
        "dv_calculado": f"{dv:02d}",
        "dv_valido": f"{dv:02d}" == dd,
        "tribunal_datajud": alias,
    }


# ------------------------------------------------------------------------ DataJud

PALAVRAS_JULGAMENTO = ("julg", "provimento", "acord", "acórd", "transit", "trânsit", "procede",
                       "conhec", "homolog", "baixa definitiva", "decis")


def consultar_datajud(numero: str, tribunal: str | None = None, chave: str | None = None) -> dict:
    info = analisar_numero_cnj(numero)
    alias = (tribunal or info["tribunal_datajud"] or "").lower().strip()
    if not alias:
        raise ErroFonte("não sei em qual tribunal procurar: informe --tribunal (ex.: tjes, tjsp, trf2, stj)")
    chave = chave or os.environ.get("DATAJUD_API_KEY") or DATAJUD_CHAVE_PUBLICA
    corpo = json.dumps({"query": {"match": {"numeroProcesso": info["digitos"]}}, "size": 10}).encode()
    try:
        bruto = http(f"{DATAJUD_BASE}/api_publica_{alias}/_search", dados=corpo,
                     cabecalhos={"Authorization": f"APIKey {chave}", "Content-Type": "application/json"})
    except ErroFonte as e:
        if "HTTP 401" in str(e) or "HTTP 403" in str(e):
            raise ErroFonte(f"{e}. A chave pública do DataJud pode ter mudado: veja a vigente em "
                            f"{DATAJUD_WIKI} e defina DATAJUD_API_KEY.") from e
        if "HTTP 404" in str(e):
            raise ErroFonte(f"{e}. O DataJud não tem o tribunal 'api_publica_{alias}'.") from e
        raise
    try:
        achados = json.loads(bruto)["hits"]["hits"]
    except (ValueError, KeyError, TypeError) as e:
        raise ErroFonte("resposta do DataJud em formato inesperado") from e
    registros = []
    for h in achados:
        s = h.get("_source", {})
        movs = sorted((m for m in s.get("movimentos") or [] if m.get("dataHora")), key=lambda m: str(m["dataHora"]))
        registros.append({
            "grau": s.get("grau"),
            "tribunal": s.get("tribunal"),
            "classe": (s.get("classe") or {}).get("nome"),
            "orgao_julgador": (s.get("orgaoJulgador") or {}).get("nome"),
            "data_ajuizamento": data_br(s.get("dataAjuizamento")),
            "ultima_atualizacao": data_br(s.get("dataHoraUltimaAtualizacao")),
            "assuntos": [a.get("nome") for a in (s.get("assuntos") or []) if isinstance(a, dict) and a.get("nome")],
            "movimentos_de_julgamento": [
                f"{data_br(m['dataHora'])} {m.get('nome', '')}".strip() for m in movs
                if any(p in sem_acento(m.get("nome", "")) for p in map(sem_acento, PALAVRAS_JULGAMENTO))
            ][-8:],
            "ultimos_movimentos": [f"{data_br(m['dataHora'])} {m.get('nome', '')}".strip() for m in movs[-6:]],
        })
    return {"numero": info, "tribunal_consultado": alias, "encontrado": bool(registros), "registros": registros,
            "fonte": "API Pública do DataJud (CNJ)", "consultado_em": dt.date.today().isoformat()}


def imprimir_processo(r: dict) -> None:
    n = r["numero"]
    print(f"Processo {n['formatado']}")
    if not n["dv_valido"]:
        print(f"  ⛔ DÍGITO VERIFICADOR NÃO CONFERE (informado {n['dv_informado']}, calculado {n['dv_calculado']}): "
              f"o número citado tem erro de digitação.")
    else:
        print("  Dígito verificador: confere.")
    print(f"  Fonte: {r['fonte']} — tribunal consultado: {r['tribunal_consultado'].upper()}")
    if not r["encontrado"]:
        print("  ❌ NÃO ENCONTRADO no DataJud. Pode ser número errado, processo sigiloso ou base desatualizada.")
        print("     Sem outra fonte oficial, trate o precedente como NÃO LOCALIZADO (sem fonte, sem peça).")
        return
    for i, reg in enumerate(r["registros"], 1):
        print(f"  [{i}] grau {reg['grau'] or '?'} · {reg['classe'] or 'classe ?'} · {reg['orgao_julgador'] or 'órgão ?'}")
        print(f"      ajuizamento {reg['data_ajuizamento'] or '?'} · atualizado em {reg['ultima_atualizacao'] or '?'}")
        if reg["assuntos"]:
            print(f"      assuntos: {'; '.join(reg['assuntos'][:5])}")
        for m in reg["movimentos_de_julgamento"]:
            print(f"      ⚖ {m}")
        if not reg["movimentos_de_julgamento"]:
            for m in reg["ultimos_movimentos"]:
                print(f"      · {m}")
    print("  ✅ O processo EXISTE. O DataJud traz metadados, não a ementa: confira relator, data do")
    print("     julgamento, resultado e valores no inteiro teor, no site do tribunal, antes de citar.")


# ---------------------------------------------------------------- STJ: recursos

def stj_recursos(slug: str, cache: Path, validade_h: int = 24) -> list[dict]:
    """Lista os arquivos de um conjunto do portal do STJ: API do CKAN e, se falhar, a página do conjunto."""
    arq = cache / "stj" / f"_recursos_{slug}.json"
    if arq.exists() and time.time() - arq.stat().st_mtime < validade_h * 3600:
        return json.loads(arq.read_text("utf-8"))
    recursos: list[dict] = []
    try:
        j = json.loads(http(f"{STJ_BASE}/api/3/action/package_show?id={slug}"))
        for r in j["result"]["resources"]:
            if r.get("url"):
                recursos.append({"nome": r.get("name") or r["url"].rsplit("/", 1)[-1], "url": r["url"],
                                 "modificado": r.get("last_modified") or r.get("created") or ""})
    except (ErroFonte, ValueError, KeyError, TypeError):
        html = http(f"{STJ_BASE}/dataset/{slug}").decode("utf-8", "replace")
        vistos = set()
        for url in re.findall(r'href="(https://dadosabertos\.web\.stj\.jus\.br/dataset/[^"]+/download/[^"]+)"', html):
            if url not in vistos:
                vistos.add(url)
                recursos.append({"nome": url.rsplit("/", 1)[-1], "url": url, "modificado": ""})
    if not recursos:
        raise ErroFonte(f"não achei arquivos no conjunto '{slug}' do portal do STJ")
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(json.dumps(recursos, ensure_ascii=False), "utf-8")
    return recursos


def stj_baixar(url: str, destino: Path, avisar: bool = True) -> Path:
    if destino.exists() and destino.stat().st_size > 0:
        return destino
    if avisar:
        print(f"  baixando {url.rsplit('/', 1)[-1]} …", file=sys.stderr)
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(destino.suffix + ".parcial")
    tmp.write_bytes(http(url, timeout=300))
    tmp.replace(destino)
    return destino


# ---------------------------------------------------------------- STJ: acórdãos

def separar_termos(termos: list[str]) -> list[str]:
    return [sem_acento(t).strip() for t in termos if t and t.strip()]


def contem(texto_norm: str, termos: list[str], qualquer: bool = False) -> bool:
    achou = [t in texto_norm for t in termos]
    return any(achou) if qualquer else all(achou)


def trecho(texto: str, termos: list[str], largura: int = 320) -> str:
    plano = re.sub(r"\s+", " ", texto or "").strip()
    norm = sem_acento(plano)
    pos = min((norm.find(t) for t in termos if t in norm), default=0)
    ini = max(0, pos - largura // 3)
    corte = plano[ini:ini + largura]
    return ("…" if ini else "") + corte + ("…" if ini + largura < len(plano) else "")


def stj_publicacao(valor: str) -> tuple[str, str]:
    m = re.search(r"(\w+)\s+DATA:\s*(\d{2}/\d{2}/\d{4})", valor or "")
    return (m.group(1), m.group(2)) if m else ("", "")


def stj_registro(valor: str) -> str:
    d = re.sub(r"\D", "", valor or "")
    return f"{d[:4]}/{d[4:11]}-{d[11]}" if len(d) == 12 else (valor or "")


def stj_peso_orgao(ac: dict, peso_do_conjunto: int) -> int:
    """Peso pelo órgão que consta do próprio acórdão; se o campo vier vazio, vale o do conjunto de dados."""
    nome = sem_acento(ac.get("nomeOrgaoJulgador") or "")
    if "corte especial" in nome:
        return 3
    if "secao" in nome:
        return 2
    if "turma" in nome:
        return 1
    return peso_do_conjunto


def stj_classificar(ac: dict, peso_orgao: int) -> tuple[int, str]:
    """Devolve (pontos, rótulo) de força: precedente qualificado > Corte Especial > Seção > Turma."""
    peso_orgao = stj_peso_orgao(ac, peso_orgao)
    qualificado = bool((ac.get("tema") or "").strip() or (ac.get("teseJuridica") or "").strip())
    pontos = peso_orgao + (3 if qualificado else 0)
    if qualificado:
        return pontos, "precedente qualificado (tema/tese): observância obrigatória (CPC, art. 927, III)"
    return pontos, {3: "Corte Especial", 2: "Seção (uniformiza as Turmas)", 1: "Turma (persuasivo)"}[peso_orgao]


def stj_citacao(ac: dict) -> str:
    veiculo, pub = stj_publicacao(ac.get("dataPublicacao", ""))
    partes = [f"STJ, {ac.get('siglaClasse', '?')} {milhar(ac.get('numeroProcesso', ''))}",
              f"Rel. Min. {nome_proprio(ac.get('ministroRelator', '?'))}",
              nome_proprio(ac.get("nomeOrgaoJulgador", "?")),
              f"j. {data_br(ac.get('dataDecisao')) or '?'}"]
    if pub:
        partes.append(f"{veiculo} {pub}")
    return ", ".join(partes)


def pesquisar_stj(termos: list[str], orgaos: list[str], meses: int, cache: Path, *, qualquer: bool = False,
                  desde: str | None = None, classe: str | None = None, relator: str | None = None,
                  maximo: int = 10, avisar: bool = True) -> dict:
    alvo = separar_termos(termos)
    if not alvo:
        raise ErroFonte("informe ao menos um termo de pesquisa")
    vistos: dict[str, dict] = {}
    arquivos_lidos = []
    for chave in orgaos:
        slug, nome_orgao, peso = STJ_ORGAOS[chave]
        mensais = sorted((r for r in stj_recursos(slug, cache) if re.fullmatch(r"\d{8}\.json", r["nome"])),
                         key=lambda r: r["nome"], reverse=True)[:max(1, meses)]
        for rec in mensais:
            caminho = stj_baixar(rec["url"], cache / "stj" / slug / rec["nome"], avisar)
            arquivos_lidos.append(f"{nome_orgao}: {rec['nome']}")
            try:
                itens = json.loads(caminho.read_text("utf-8"))
            except ValueError as e:
                raise ErroFonte(f"arquivo do STJ ilegível: {caminho} (apague-o e rode de novo)") from e
            for ac in itens:
                ident = str(ac.get("id") or ac.get("numeroRegistro") or id(ac))
                if ident in vistos:
                    continue
                campo = sem_acento(" ".join(str(ac.get(k) or "") for k in ("ementa", "teseJuridica", "tema", "termosAuxiliares")))
                if not contem(campo, alvo, qualquer):
                    continue
                if desde and data_iso(ac.get("dataDecisao")) < desde:
                    continue
                if classe and sem_acento(ac.get("siglaClasse", "")) != sem_acento(classe):
                    continue
                if relator and sem_acento(relator) not in sem_acento(ac.get("ministroRelator", "")):
                    continue
                pontos, rotulo = stj_classificar(ac, peso)
                veiculo, pub = stj_publicacao(ac.get("dataPublicacao", ""))
                vistos[ident] = {
                    "forca_pontos": pontos, "forca": rotulo,
                    "citacao": stj_citacao(ac),
                    "classe": ac.get("siglaClasse"), "numero": ac.get("numeroProcesso"),
                    "registro": stj_registro(ac.get("numeroRegistro", "")),
                    "relator": ac.get("ministroRelator"), "orgao": ac.get("nomeOrgaoJulgador"),
                    "data_julgamento": data_iso(ac.get("dataDecisao")), "publicacao": f"{veiculo} {pub}".strip(),
                    "tema": ac.get("tema"), "tese": ac.get("teseJuridica"),
                    "trecho_ementa": trecho(ac.get("ementa", ""), alvo),
                    "conferir_em": "https://processo.stj.jus.br/processo/pesquisa/?tipoPesquisa=tipoPesquisaNumeroRegistro&termo="
                                   + re.sub(r"\D", "", ac.get("numeroRegistro", "") or ""),
                }
    ordenados = sorted(vistos.values(), key=lambda a: (a["forca_pontos"], a["data_julgamento"]), reverse=True)
    return {"termos": termos, "total": len(ordenados), "resultados": ordenados[:maximo], "arquivos": arquivos_lidos,
            "fonte": "Portal de Dados Abertos do STJ — Espelhos de acórdãos (CC-BY)",
            "consultado_em": dt.date.today().isoformat()}


def imprimir_stj(r: dict) -> None:
    print(f"STJ — {r['total']} acórdão(s) com os termos {r['termos']} em {len(r['arquivos'])} arquivo(s) mensal(is).")
    print("Ordem: força do precedente, depois data do julgamento (mais recente primeiro).\n")
    for i, a in enumerate(r["resultados"], 1):
        print(f"{i}. {a['citacao']}")
        print(f"   Força: {a['forca']}")
        if a.get("tema"):
            print(f"   Tema: {a['tema']}")
        if a.get("tese"):
            print(f"   Tese: {re.sub(chr(10), ' ', a['tese'])[:400]}")
        print(f"   Registro {a['registro']} · conferir: {a['conferir_em']}")
        print(f"   Ementa: {a['trecho_ementa']}\n")
    if not r["resultados"]:
        print("Nada encontrado. Tente menos termos, sinônimos, --meses maior ou --area todas.")
    print("Atenção: os dados abertos não trazem a UF do processo nem dizem se o julgado foi superado.")
    print("Antes de citar, abra o acórdão no site do STJ e copie a ementa de lá.")


# ------------------------------------------------------------------- STJ: temas

def _chave(nome: str) -> str:
    return re.sub(r"[^a-z0-9]", "", sem_acento(nome))


def ler_csv_tolerante(bruto: bytes) -> list[dict]:
    for cod in ("utf-8-sig", "latin-1"):
        try:
            texto = bruto.decode(cod)
            break
        except UnicodeDecodeError:
            continue
    primeira = texto.split("\n", 1)[0]
    sep = ";" if primeira.count(";") >= primeira.count(",") else ","
    csv.field_size_limit(10 ** 9)
    leitor = csv.DictReader(io.StringIO(texto), delimiter=sep)
    return [{_chave(k): (v or "").strip() for k, v in linha.items() if k} for linha in leitor]


def stj_temas(cache: Path, validade_h: int = 168, avisar: bool = True) -> list[dict]:
    """Baixa a tabela de temas. O conjunto tem mais de um arquivo com nome parecido (dados e dicionário):
    fica com o que tiver as colunas de dados e mais linhas."""
    arq = cache / "stj" / "temas.csv"
    if arq.exists() and time.time() - arq.stat().st_mtime < validade_h * 3600:
        return ler_csv_tolerante(arq.read_bytes())
    csvs = [r for r in stj_recursos(STJ_TEMAS_SLUG, cache, validade_h=min(validade_h, 24))
            if r["url"].lower().split("?")[0].endswith(".csv")
            and "dicion" not in sem_acento(r["nome"]) and "dicion" not in sem_acento(r["url"])]
    # pelo nome quando dá; se o portal mudar os nomes, tenta os CSV do conjunto e decide pelas colunas
    candidatos = [r for r in csvs if "tema" in sem_acento(r["nome"])] or csvs
    melhor: tuple[int, bytes] | None = None
    for r in sorted(candidatos, key=lambda r: r["modificado"], reverse=True)[:6]:
        if avisar:
            print(f"  baixando {r['nome']} …", file=sys.stderr)
        bruto = http(r["url"], timeout=300)
        linhas = ler_csv_tolerante(bruto)
        if linhas and "numeroprecedente" in linhas[0] and "tesefirmada" in linhas[0]:
            if melhor is None or len(linhas) > melhor[0]:
                melhor = (len(linhas), bruto)
    if melhor is None:
        raise ErroFonte("não achei a tabela de temas no conjunto de precedentes qualificados do STJ")
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_bytes(melhor[1])
    return ler_csv_tolerante(melhor[1])


def link_tema(tipo: str, numero: str) -> str:
    base = "https://processo.stj.jus.br/repetitivos/temas_repetitivos/pesquisa.jsp"
    n = re.sub(r"\D", "", numero)
    if n and "repetitivo" in sem_acento(tipo):
        return f"{base}?novaConsulta=true&tipo_pesquisa=T&cod_tema_inicial={n}&cod_tema_final={n}"
    return base


def pesquisar_temas(termos: list[str], cache: Path, *, numero: str | None = None, qualquer: bool = False,
                    maximo: int = 10, avisar: bool = True) -> dict:
    alvo = separar_termos(termos)
    saida = []
    for t in stj_temas(cache, avisar=avisar):
        num = t.get("numeroprecedente", "")
        if numero and re.sub(r"\D", "", num) != re.sub(r"\D", "", numero):
            continue
        campo = sem_acento(" ".join(t.get(k, "") for k in ("questaosubmetidaajulgamento", "tesefirmada", "assuntos",
                                                           "delimitacaojulgado", "informacoescomplementares")))
        if alvo and not contem(campo, alvo, qualquer):
            continue
        situacao = t.get("situacao", "")
        alerta = ""
        s = sem_acento(situacao)
        if "cancel" in s:
            alerta = "CANCELADO: não citar como precedente vigente"
        elif "revis" in s:
            alerta = "EM REVISÃO: conferir a tese atual"
        elif not t.get("tesefirmada"):
            alerta = "sem tese firmada (afetado/pendente): não é precedente ainda; ver se há suspensão de processos"
        saida.append({
            "tipo": t.get("tipoprecedente", ""), "numero": num, "situacao": situacao, "alerta": alerta,
            "orgao": t.get("orgaojulgador", ""), "data_julgamento": t.get("datajulgamento", ""),
            "questao": t.get("questaosubmetidaajulgamento", ""), "tese": t.get("tesefirmada", ""),
            "repercussao_geral_stf": t.get("numerorepercussaogeralstf", ""),
            "sumula_originada": t.get("sumulaoriginada", ""),
            "conferir_em": link_tema(t.get("tipoprecedente", ""), num),
        })

    def ordem(t):
        d = t["data_julgamento"]
        m = re.search(r"(\d{2})/(\d{2})/(\d{4})", d)
        iso = f"{m.group(3)}{m.group(2)}{m.group(1)}" if m else re.sub(r"\D", "", d)[:8]
        return (bool(t["tese"]) and not t["alerta"], iso)

    saida.sort(key=ordem, reverse=True)
    return {"termos": termos, "numero": numero, "total": len(saida), "resultados": saida[:maximo],
            "fonte": "Portal de Dados Abertos do STJ — Precedentes qualificados (CC-BY)",
            "consultado_em": dt.date.today().isoformat()}


def imprimir_temas(r: dict) -> None:
    print(f"STJ — {r['total']} precedente(s) qualificado(s). Com tese firmada e vigente primeiro; depois por data.\n")
    for i, t in enumerate(r["resultados"], 1):
        print(f"{i}. {t['tipo']} {t['numero']} — {t['orgao'] or 'órgão ?'} — situação: {t['situacao'] or '?'}")
        if t["alerta"]:
            print(f"   ⚠ {t['alerta']}")
        if t["data_julgamento"]:
            print(f"   Julgado em: {t['data_julgamento']}")
        print(f"   Questão: {t['questao'][:500]}")
        if t["tese"]:
            print(f"   Tese firmada: {t['tese'][:900]}")
        if t["repercussao_geral_stf"]:
            print(f"   Repercussão geral correlata (STF): tema {t['repercussao_geral_stf']}")
        if t["sumula_originada"]:
            print(f"   Súmula originada: {t['sumula_originada']}")
        print(f"   Conferir: {t['conferir_em']}\n")
    if not r["resultados"]:
        print("Nenhum precedente qualificado do STJ com esses termos.")
    print("Tese de repetitivo/IAC é de observância obrigatória (CPC, art. 927, III). Copie a tese do site do STJ.")


# ---------------------------------------------------------------------- autoteste

def autoteste(cache: Path) -> int:
    falhas = 0

    def passo(nome, funcao):
        nonlocal falhas
        try:
            print(f"  ✅ {nome}: {funcao()}")
        except Exception as e:  # noqa: BLE001 - o autoteste relata qualquer falha
            falhas += 1
            print(f"  ❌ {nome}: {e}")

    print("Testando o acesso às fontes oficiais a partir desta máquina:")
    chave = os.environ.get("DATAJUD_API_KEY") or DATAJUD_CHAVE_PUBLICA
    passo("DataJud (CNJ)", lambda: "respondeu, " + str(json.loads(http(
        f"{DATAJUD_BASE}/api_publica_stj/_search", dados=json.dumps({"size": 1, "query": {"match_all": {}}}).encode(),
        cabecalhos={"Authorization": f"APIKey {chave}", "Content-Type": "application/json"}))["hits"]["total"]))
    passo("STJ — API do portal", lambda: f"{len(json.loads(http(f'{STJ_BASE}/api/3/action/package_show?id={STJ_TEMAS_SLUG}'))['result']['resources'])} arquivos em precedentes qualificados")
    passo("STJ — página do conjunto", lambda: f"{len(re.findall(r'/download/', http(f'{STJ_BASE}/dataset/espelhos-de-acordaos-segunda-secao').decode('utf-8', 'replace')))} links de download")
    passo("STJ — precedentes qualificados", lambda: f"{len(stj_temas(cache, validade_h=0, avisar=False))} temas lidos")
    if falhas:
        print(f"\n{falhas} fonte(s) falharam. Sem rede para estes endereços (ex.: ambiente em nuvem com lista de")
        print("domínios), use a pesquisa na web restrita aos domínios de lib/fontes-confiaveis.md.")
    else:
        print("\nTudo certo.")
    return 1 if falhas else 0


# --------------------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Busca e confere jurisprudência em fontes oficiais (DataJud/CNJ e Dados Abertos do STJ).")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    ap.add_argument("--cache", help="pasta de cache (padrão: ~/.cache/redator-adversarial-plus)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("processo", help="confere um número de processo no DataJud")
    p.add_argument("numero")
    p.add_argument("--tribunal", help="alias do DataJud (tjes, tjsp, trf2, stj…); padrão: pelo próprio número")
    p.add_argument("--so-digito", action="store_true", help="só valida o dígito verificador, sem rede")

    p = sub.add_parser("stj", help="pesquisa ementas do STJ (espelhos de acórdãos)")
    p.add_argument("termos", nargs="+", help='palavras ou "expressões entre aspas"; todas precisam aparecer')
    p.add_argument("--area", choices=sorted(STJ_AREAS), default="privado", help="grupo de órgãos (padrão: privado)")
    p.add_argument("--orgaos", help="lista separada por vírgula: " + ", ".join(STJ_ORGAOS))
    p.add_argument("--meses", type=int, default=6, help="quantos arquivos mensais recentes por órgão (padrão: 6)")
    p.add_argument("--desde", help="só julgados a partir de AAAA-MM-DD")
    p.add_argument("--classe", help="ex.: REsp, AREsp, EREsp")
    p.add_argument("--relator")
    p.add_argument("--qualquer", action="store_true", help="basta um dos termos")
    p.add_argument("--max", type=int, default=10)

    p = sub.add_parser("temas", help="pesquisa precedentes qualificados do STJ")
    p.add_argument("termos", nargs="*")
    p.add_argument("--numero", help="número do tema")
    p.add_argument("--qualquer", action="store_true")
    p.add_argument("--max", type=int, default=10)

    sub.add_parser("autoteste", help="testa o acesso às fontes")

    a = ap.parse_args(argv)
    cache = pasta_cache(a.cache)
    try:
        if a.cmd == "processo":
            if a.so_digito:
                r = {"numero": analisar_numero_cnj(a.numero)}
                print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else
                      f"{r['numero']['formatado']}: dígito verificador "
                      + ("confere" if r["numero"]["dv_valido"] else f"NÃO confere (calculado {r['numero']['dv_calculado']})")
                      + f"; tribunal no DataJud: {r['numero']['tribunal_datajud'] or '?'}")
                return 0 if r["numero"]["dv_valido"] else 2
            r = consultar_datajud(a.numero, a.tribunal)
            print(json.dumps(r, ensure_ascii=False, indent=2)) if a.json else imprimir_processo(r)
            return 0 if r["encontrado"] and r["numero"]["dv_valido"] else 2
        if a.cmd == "stj":
            orgaos = [o.strip() for o in a.orgaos.split(",")] if a.orgaos else STJ_AREAS[a.area]
            desconhecidos = [o for o in orgaos if o not in STJ_ORGAOS]
            if desconhecidos:
                raise ErroFonte(f"órgão desconhecido: {desconhecidos}. Use: {', '.join(STJ_ORGAOS)}")
            r = pesquisar_stj(a.termos, orgaos, a.meses, cache, qualquer=a.qualquer, desde=a.desde,
                              classe=a.classe, relator=a.relator, maximo=a.max, avisar=not a.json)
            print(json.dumps(r, ensure_ascii=False, indent=2)) if a.json else imprimir_stj(r)
            return 0
        if a.cmd == "temas":
            if not a.termos and not a.numero:
                raise ErroFonte("informe termos ou --numero")
            r = pesquisar_temas(a.termos, cache, numero=a.numero, qualquer=a.qualquer, maximo=a.max, avisar=not a.json)
            print(json.dumps(r, ensure_ascii=False, indent=2)) if a.json else imprimir_temas(r)
            return 0
        if a.cmd == "autoteste":
            return autoteste(cache)
    except ValueError as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2
    except ErroFonte as e:
        print(f"FALHA NA FONTE: {e}", file=sys.stderr)
        print("Se esta máquina não alcança as fontes, use a pesquisa na web restrita aos domínios de "
              "lib/fontes-confiaveis.md e diga no relatório qual caminho foi usado.", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
