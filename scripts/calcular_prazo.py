#!/usr/bin/env python3
"""Calcula o termo final de um prazo processual e mostra a conta dia a dia.

Uso:
    calcular_prazo.py --ciencia 2026-11-17 --dias 10
    calcular_prazo.py --disponibilizacao 2026-11-16 --dias 10
    calcular_prazo.py --ciencia 2026-12-01 --dias 10 --feriados 2026-12-07
    calcular_prazo.py --ciencia 2026-03-02 --dias 15 --corridos

Regras aplicadas (CPC):
  - exclui o dia do começo e inclui o do vencimento (art. 224);
  - prazo em dias conta só dias úteis (art. 219; nos Juizados, Lei 9.099/1995, art. 12-A);
  - publicação = primeiro dia útil seguinte à disponibilização no Diário (art. 224, § 2º);
  - a contagem começa no primeiro dia útil seguinte à ciência/publicação (art. 224, § 3º);
  - prazos suspensos de 20/12 a 20/01 (art. 220);
  - sábados, domingos e dias sem expediente não são úteis (art. 216).

O script já conhece os feriados nacionais, a Sexta-feira Santa e o Dia da Justiça
(8/12). Carnaval, Corpus Christi, feriados estaduais e municipais e suspensões de
expediente variam por tribunal: informe-os em --feriados. O resultado é um apoio:
CONFIRA o calendário do tribunal e o prazo indicado no próprio sistema (PJe, e-SAJ…).

Só biblioteca padrão do Python (3.9+). Não usa rede.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
UM_DIA = dt.timedelta(days=1)


def pascoa(ano: int) -> dt.date:
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return dt.date(ano, mes, dia)


def feriados_base(ano: int) -> dict[dt.date, str]:
    fixos = {(1, 1): "Confraternização Universal", (4, 21): "Tiradentes", (5, 1): "Dia do Trabalho",
             (9, 7): "Independência", (10, 12): "Nossa Senhora Aparecida", (11, 2): "Finados",
             (11, 15): "Proclamação da República", (11, 20): "Consciência Negra",
             (12, 8): "Dia da Justiça (feriado forense)", (12, 25): "Natal"}
    f = {dt.date(ano, m, d): nome for (m, d), nome in fixos.items()}
    f[pascoa(ano) - 2 * UM_DIA] = "Sexta-feira Santa"
    return f


def pontos_facultativos(ano: int) -> dict[dt.date, str]:
    """Dias em que muitos tribunais não têm expediente, mas que NÃO entram na conta sem --feriados."""
    p = pascoa(ano)
    return {p - 48 * UM_DIA: "segunda de Carnaval", p - 47 * UM_DIA: "terça de Carnaval",
            p - 46 * UM_DIA: "Quarta-feira de Cinzas", p - 3 * UM_DIA: "Quinta-feira Santa",
            p + 60 * UM_DIA: "Corpus Christi"}


def em_recesso(d: dt.date) -> bool:
    return (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 20)


class Calendario:
    def __init__(self, extras: dict[dt.date, str] | None = None, ignorar: set[dt.date] | None = None, recesso: bool = True):
        self.extras = extras or {}
        self.ignorar = ignorar or set()
        self.recesso = recesso

    def motivo(self, d: dt.date) -> str | None:
        """Por que o dia não é útil (None se for útil)."""
        if self.recesso and em_recesso(d):
            return "suspensão de 20/12 a 20/01 (CPC, art. 220)"
        if d.weekday() >= 5:
            return DIAS[d.weekday()]
        if d in self.extras:
            return self.extras[d]
        if d in self.ignorar:
            return None
        return feriados_base(d.year).get(d)

    def proximo_util(self, d: dt.date) -> dt.date:
        d += UM_DIA
        while self.motivo(d):
            d += UM_DIA
        return d


def calcular(dias: int, *, ciencia: dt.date | None = None, disponibilizacao: dt.date | None = None,
             uteis: bool = True, cal: Calendario | None = None) -> dict:
    cal = cal or Calendario()
    if (ciencia is None) == (disponibilizacao is None):
        raise ValueError("informe --ciencia OU --disponibilizacao")
    if dias < 1:
        raise ValueError("--dias deve ser 1 ou mais")
    publicacao = cal.proximo_util(disponibilizacao) if disponibilizacao else None
    marco = publicacao or ciencia
    contados: list[dt.date] = []
    pulados: list[tuple[dt.date, str]] = []
    d = marco
    if uteis:
        while len(contados) < dias:
            d += UM_DIA
            m = cal.motivo(d)
            if m:
                pulados.append((d, m))
            else:
                contados.append(d)
    else:
        inicio = cal.proximo_util(marco)  # o primeiro dia da contagem tem de ser útil (art. 224, § 3º)
        d = marco + UM_DIA
        while d < inicio:
            pulados.append((d, cal.motivo(d)))
            d += UM_DIA
        contados.append(inicio)
        d = inicio
        while len(contados) < dias:
            d += UM_DIA
            if cal.recesso and em_recesso(d):
                pulados.append((d, cal.motivo(d)))
            else:
                contados.append(d)
        while cal.motivo(contados[-1]):  # vencimento em dia sem expediente prorroga (art. 224, § 1º)
            pulados.append((contados[-1], f"{cal.motivo(contados[-1])} — vencimento prorrogado"))
            contados[-1] += UM_DIA
    inicio, fim = contados[0], contados[-1]
    alertas = []
    desde = (disponibilizacao or marco) + UM_DIA
    for ano in sorted({desde.year, fim.year}):
        for dia, nome in sorted(pontos_facultativos(ano).items()):
            if desde <= dia <= fim and dia not in cal.extras and dia.weekday() < 5 and not cal.motivo(dia):
                alertas.append(f"{dia:%d/%m/%Y} ({nome}) foi tratado como dia útil; muitos tribunais não têm expediente. "
                               f"Se for o caso, rode de novo com --feriados {dia.isoformat()}.")
    return {"marco": marco, "publicacao": publicacao, "inicio": inicio, "termo_final": fim, "dias": dias,
            "tipo": "úteis" if uteis else "corridos", "contados": contados, "pulados": pulados, "alertas": alertas}


def _data(s: str) -> dt.date:
    s = s.strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return dt.datetime.strptime(s, formato).date()
        except ValueError:
            pass
    raise argparse.ArgumentTypeError(f"data inválida: {s} (use AAAA-MM-DD ou DD/MM/AAAA)")


def _lista(s: str) -> dict[dt.date, str]:
    saida = {}
    for item in filter(None, (x.strip() for x in s.split(","))):
        data, _, nome = item.partition(":")
        saida[_data(data)] = nome.strip() or "sem expediente (informado)"
    return saida


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Calcula o termo final de um prazo processual (CPC, arts. 216, 219, 220 e 224).")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--ciencia", type=_data, help="data da ciência/intimação (ou da publicação)")
    g.add_argument("--disponibilizacao", type=_data, help="data da disponibilização no Diário eletrônico")
    ap.add_argument("--dias", type=int, required=True)
    ap.add_argument("--corridos", action="store_true", help="conta dias corridos (padrão: dias úteis)")
    ap.add_argument("--feriados", type=_lista, default={},
                    help="dias sem expediente no tribunal, separados por vírgula: 2026-12-07,2026-06-04:Corpus Christi")
    ap.add_argument("--ignorar", type=_lista, default={}, help="datas do calendário-base em que o tribunal TEM expediente")
    ap.add_argument("--sem-recesso", action="store_true", help="não aplicar a suspensão de 20/12 a 20/01")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    cal = Calendario(a.feriados, set(a.ignorar), recesso=not a.sem_recesso)
    try:
        r = calcular(a.dias, ciencia=a.ciencia, disponibilizacao=a.disponibilizacao, uteis=not a.corridos, cal=cal)
    except ValueError as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2
    if a.json:
        saida = dict(r, contados=[d.isoformat() for d in r["contados"]], pulados=[[d.isoformat(), m] for d, m in r["pulados"]])
        print(json.dumps({k: (v.isoformat() if isinstance(v, dt.date) else v) for k, v in saida.items()},
                         ensure_ascii=False, indent=2))
        return 0
    f = r["termo_final"]
    print(f"TERMO FINAL: {f:%d/%m/%Y} ({DIAS[f.weekday()]}) — {r['dias']} dias {r['tipo']}")
    if r["publicacao"]:
        print(f"Disponibilização em {a.disponibilizacao:%d/%m/%Y}; publicação em {r['publicacao']:%d/%m/%Y}.")
    print(f"Marco (ciência/publicação): {r['marco']:%d/%m/%Y}. A contagem começa em {r['inicio']:%d/%m/%Y}.")
    print("\nDias contados:")
    for i, d in enumerate(r["contados"], 1):
        print(f"  {i:>3}. {d:%d/%m/%Y} ({DIAS[d.weekday()]})")
    outros = [(d, m) for d, m in r["pulados"] if m not in ("sábado", "domingo")]
    if outros:
        print("\nDias não contados (além de sábados e domingos):")
        recesso = [d for d, m in outros if "art. 220" in m]
        for d, m in outros:
            if "art. 220" not in m:
                print(f"  {d:%d/%m/%Y}: {m}")
        if recesso:
            print(f"  {recesso[0]:%d/%m/%Y} a {recesso[-1]:%d/%m/%Y}: suspensão de 20/12 a 20/01 (CPC, art. 220)")
    for alerta in r["alertas"]:
        print(f"\n⚠ {alerta}")
    print("\nConfira o calendário do tribunal (feriados locais e suspensões de expediente) e o prazo do sistema.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
