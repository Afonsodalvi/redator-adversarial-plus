#!/usr/bin/env python3
"""Registro de eventos encadeado por hash (opcional), para o escritório provar o que foi feito e quando.

Uso:
    registrar_evento.py registrar --event revisao_adversarial --case-id CASO-042 --actor "Fulano" \\
        --payload '{"bloqueantes": 3, "parecer": "corrigir e protocolar"}'
    registrar_evento.py verificar

O arquivo padrão é evidence/log.jsonl (fora do Git: veja o .gitignore). Cada linha guarda o hash
SHA-256 da linha anterior; qualquer alteração retroativa quebra a cadeia e `verificar` aponta onde.

LGPD: registre o mínimo. Use um identificador interno em --case-id, não o nome do cliente, e não
ponha dados pessoais no payload. Só biblioteca padrão do Python (3.9+). Não usa rede.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

PADRAO = Path(__file__).resolve().parent.parent / "evidence" / "log.jsonl"


def _hash(entrada: dict) -> str:
    base = {k: v for k, v in entrada.items() if k != "hash"}
    return hashlib.sha256(json.dumps(base, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def ler(log: Path) -> list[dict]:
    if not log.exists():
        return []
    return [json.loads(linha) for linha in log.read_text("utf-8").splitlines() if linha.strip()]


def verificar(log: Path) -> str | None:
    """Devolve None se a cadeia está íntegra; senão, a descrição do primeiro problema."""
    anterior = "genesis"
    try:
        entradas = ler(log)
    except ValueError as e:
        return f"linha ilegível: {e}"
    for i, e in enumerate(entradas, 1):
        if e.get("prev_hash") != anterior:
            return f"linha {i}: prev_hash não bate com a linha anterior"
        if e.get("hash") != _hash(e):
            return f"linha {i}: conteúdo alterado depois do registro"
        anterior = e["hash"]
    return None


def registrar(log: Path, event: str, case_id: str, actor: str, payload: dict, agora: str | None = None) -> dict:
    problema = verificar(log)
    if problema:
        raise ValueError(f"o log está corrompido ({problema}); nada foi acrescentado")
    entradas = ler(log)
    entrada = {"ts": agora or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "event": event,
               "case_id": case_id, "actor": actor, "payload": payload,
               "prev_hash": entradas[-1]["hash"] if entradas else "genesis"}
    entrada["hash"] = _hash(entrada)
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entrada, ensure_ascii=False) + "\n")
    return entrada


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Registro de eventos encadeado por hash (SHA-256).")
    ap.add_argument("--log", type=Path, default=PADRAO)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("registrar")
    r.add_argument("--event", required=True)
    r.add_argument("--case-id", required=True, help="identificador interno do caso (não o nome do cliente)")
    r.add_argument("--actor", required=True)
    r.add_argument("--payload", default="{}", help="JSON com o resumo do evento, sem dados pessoais")
    sub.add_parser("verificar")
    a = ap.parse_args(argv)
    if a.cmd == "registrar":
        try:
            e = registrar(a.log, a.event, a.case_id, a.actor, json.loads(a.payload))
        except ValueError as erro:
            print(f"ERRO: {erro}", file=sys.stderr)
            return 2
        print(f"registrado em {a.log}: {e['event']} {e['ts']} hash {e['hash'][:12]}…")
        return 0
    problema = verificar(a.log)
    print(f"❌ cadeia quebrada — {problema}" if problema else f"✅ cadeia íntegra ({len(ler(a.log))} registro(s)) em {a.log}")
    return 1 if problema else 0


if __name__ == "__main__":
    sys.exit(main())
