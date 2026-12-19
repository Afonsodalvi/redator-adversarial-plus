# Lib — Conferência dos precedentes que a peça já cita

Regra: **sem fonte oficial, sem precedente.** Roteiro curto; o método completo está em `workflows/pesquisa-jurisprudencia.md`.

## Para cada precedente citado

1. **O número fecha?** Processo com numeração única: `python3 scripts/buscar_jurisprudencia.py processo NUMERO --so-digito` (sem rede). Dígito que não confere = número digitado errado ou inventado.
2. **O processo existe?** `processo NUMERO` (DataJud). Para acórdão do STJ: `stj` com dois termos da ementa e `--classe`, ou a pesquisa do próprio STJ pelo caminho B.
3. **A identificação bate?** Classe, número, órgão julgador, relator, data do julgamento e da publicação.
4. **O trecho entre aspas é literal?** Conferir na ementa ou no inteiro teor, no site do tribunal. Leia a ementa inteira.
5. **Continua valendo?** Testes de atualidade de `lib/hierarquia-precedentes.md`.
6. **Serve ao caso?** Uma linha sobre a semelhança dos fatos.

## Status

| Status | Critério | Severidade |
|---|---|---|
| ✅ Conferido | Tudo bate com a fonte oficial | — |
| 🟡 Parcial | Existe, mas falta dado ou o trecho não foi lido na fonte | 🟡 — completar ou parafrasear |
| ❌ Não localizado | Nenhuma fonte oficial encontrou | 🟡 — retirar ou substituir; 🔴 se a tese depende dele |
| ⛔ Divergente ou superado | A fonte diz outra coisa; dígito não confere; entendimento cancelado | 🔴 |

Ementa transcrita sem identificação completa do julgado = 🟡, mesmo que verdadeira.
Existência confirmada só no DataJud = 🟡 Parcial: falta ler o que o acórdão decidiu.
