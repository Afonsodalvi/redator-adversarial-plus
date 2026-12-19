# Registro de eventos (opcional)

Para o escritório que quer provar depois **o que foi feito, quando e por quem** (prazo conferido, revisão feita, risco aceito pelo advogado). Quem grava e confere é o script — modelo de linguagem não calcula SHA-256 de forma confiável.

```bash
python3 scripts/registrar_evento.py registrar --event revisao_adversarial --case-id CASO-042 \
    --actor "Nome de quem executou" --payload '{"bloqueantes": 2, "parecer": "corrigir e protocolar"}'
python3 scripts/registrar_evento.py verificar
```

O arquivo é `evidence/log.jsonl`, **fora do Git** (`.gitignore`). Para guardar em outro lugar: `--log /caminho/log.jsonl`.

## Formato de cada linha

```json
{
  "ts": "2026-07-02T14:30:00+00:00",
  "event": "revisao_adversarial | prazo_calculado | jurisprudencia_conferida | decisao_do_advogado | peca_protocolada | retificacao",
  "case_id": "identificador interno do caso (não o nome do cliente nem o número do processo)",
  "actor": "quem executou",
  "payload": {"resumo": "sem dados pessoais"},
  "prev_hash": "hash da linha anterior (a primeira usa \"genesis\")",
  "hash": "SHA-256 desta linha"
}
```

## Regras

1. **Só acrescenta** — nunca editar nem apagar; correção é nova linha com `event: "retificacao"`.
2. **Encadeado** — cada linha guarda o hash da anterior; `verificar` aponta a primeira linha alterada ou removida. O script se recusa a acrescentar a um log corrompido.
3. **LGPD** — o mínimo necessário, com identificador interno; o log segue o sigilo do caso.
4. **Limite** — a cadeia detecta alteração no meio do arquivo; não impede que alguém apague as últimas linhas ou o arquivo todo. Para valor de prova maior, guarde cópia do último hash fora da máquina (e-mail para o sócio, por exemplo).
