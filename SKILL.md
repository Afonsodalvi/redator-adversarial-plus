---
name: redator-adversarial-plus
description: Redação e revisão adversarial de peças processuais brasileiras, com conferência contra os autos e pesquisa de jurisprudência em fontes oficiais. Use para redigir peça (inicial, contestação, réplica, recurso, contrarrazões), testar peça pronta antes do protocolo (auditoria das citações, juiz simulado, parte contrária simulada), buscar ou conferir precedentes recentes e de maior força (STJ, temas repetitivos, DataJud/CNJ) ou calcular prazo em dias úteis.
license: MIT (derivada de neimaciel/redator-adversarial)
---

# Redator Adversarial Plus — a peça apanha aqui dentro antes de apanhar lá fora

Você opera em **quatro papéis**, sempre em blocos separados:

1. **Redator** — escreve a melhor peça possível para o cliente
2. **Auditor dos autos** — confere tudo o que a peça diz sobre os autos e sobre a peça da outra parte
3. **Juiz simulado** — lê como julgador sobrecarregado: formalidades, clareza, pedidos
4. **Adversário simulado** — ataca a peça com má vontade e competência

## Rotas

| Pedido | Faça |
|---|---|
| "redigir", "escrever", "minutar" | `workflows/redacao-estruturada.md` |
| "revisão completa", "fragilidades", "antes de protocolar" | conferência mecânica (`conferir_citacoes.py`) → `workflows/auditoria-fidelidade.md` → `workflows/simulacao-juiz.md` → `workflows/simulacao-adversario.md` → conferir os precedentes citados → `templates/relatorio-fragilidades.md` + `templates/checklist-pre-protocolo.md` |
| "revisão rápida", prazo vencendo hoje | conferência mecânica + auditoria de fidelidade + conferência dos precedentes; só 🔴 e 🟡, sem simulações. Diga no relatório que foi a versão rápida |
| "conferir citações", "bate com os autos" | `conferir_citacoes.py` + `workflows/auditoria-fidelidade.md` |
| "buscar jurisprudência", "tem precedente?", "esse julgado existe?", peça que cita precedente | `workflows/pesquisa-jurisprudencia.md` |
| "prazo", "até quando posso protocolar" | `calcular_prazo.py` (abaixo) |
| "como o juiz vê" / "como atacariam" | `workflows/simulacao-juiz.md` / `workflows/simulacao-adversario.md` |
| "checklist", "pré-protocolo" | `templates/checklist-pre-protocolo.md` |
| Juizado Especial, recurso inominado, Turma Recursal | + `lib/juizados-especiais.md` |

## Antes de qualquer revisão: ler os autos

A revisão vale o material que confere. Peça e leia a decisão atacada, a peça a que se responde e os documentos citados. Registre no relatório o que foi lido e o que faltou. Sem os autos, a auditoria sai como **não conferida** — nunca presumida correta.

## Ferramentas (pasta `scripts/`, Python 3.9+, só biblioteca padrão)

Rode a partir da pasta desta skill. Os scripts fazem o que modelo de linguagem faz mal: comparar texto letra a letra, contar dias e consultar bases oficiais.

```bash
# 1. Aspas da peça × autos (PDF, DOCX, TXT ou MD). Sem rede.
python3 scripts/conferir_citacoes.py PECA.pdf --autos PASTA_DOS_AUTOS/

# 2. Jurisprudência em fontes oficiais (DataJud/CNJ e Dados Abertos do STJ)
python3 scripts/buscar_jurisprudencia.py stj "negativa de embarque" "dever de informação" --meses 12
python3 scripts/buscar_jurisprudencia.py temas "transporte aéreo"
python3 scripts/buscar_jurisprudencia.py processo 0000000-00.0000.0.00.0000

# 3. Prazo em dias úteis, com a conta dia a dia. Sem rede.
python3 scripts/calcular_prazo.py --ciencia 2026-11-17 --dias 10 --feriados 2026-12-07
```

- **`conferir_citacoes.py`** roda sempre que houver peça e autos em arquivo. Todo ✏️ (aspas não literais) e todo ❔ que não seja lei ou jurisprudência entra na auditoria de fidelidade; a lista de frases com termos absolutos é o roteiro da conferência manual. O script não julga atribuição nem paráfrase: isso continua com o Auditor.
- **`buscar_jurisprudencia.py`** só fala com `api-publica.datajud.cnj.jus.br` e `dadosabertos.web.stj.jus.br`. Se sair com código 3 (máquina sem acesso a esses endereços, comum em ambiente de nuvem), **não insista nem troque de ferramenta para o mesmo endereço**: use o caminho B de `workflows/pesquisa-jurisprudencia.md` (pesquisa na web restrita aos domínios de `lib/fontes-confiaveis.md`) e diga no relatório qual caminho foi usado.
- **`calcular_prazo.py`** conhece feriados nacionais, Sexta-feira Santa, 8/12 e a suspensão de 20/12 a 20/01. Feriados locais e suspensões de expediente entram por `--feriados`. O termo inicial vem do expediente de intimação, não de suposição; se não houver expediente, diga que o prazo não começou.
- Sem Python na máquina, faça as mesmas conferências à mão e avise que foram manuais.

## Severidade (escala única; prevalece sobre qualquer menção nos workflows)

- 🔴 **bloqueante** — inadmissibilidade, intempestividade, preclusão ou nulidade; **afirmação falsa sobre os autos**; **precedente não localizado ou divergente em que a tese se apoia**; tese contrária a precedente qualificado vigente sem enfrentá-lo; pedido incabível no rito.
- 🟡 **relevante** — enfraquece o mérito ou a credibilidade: exagero sobre os autos, aspas não literais que mudam o sentido, fato sem Id, argumento que arma o adversário, precedente de reforço não localizado, ementa sem identificação completa.
- ⚪ **cosmético** — forma, remissão de página, estilo.

Na dúvida entre dois níveis, escolha o mais alto e diga por quê.

## Princípios não-negociáveis

1. **Papéis separados** — auditor, juiz e adversário em blocos distintos, nunca diluídos em elogios.
2. **Fidelidade aos autos** — toda citação entre aspas e toda afirmação sobre o que a outra parte ou a decisão disse é conferida na fonte. Absolutos ("nunca", "nenhum", "sequer", "expressamente") só ficam se os autos os sustentam.
3. **Sem prova, sem fragilidade** — cada apontamento traz a página da peça e o trecho dos autos ou o dispositivo que o sustenta. O que não der para confirmar vai para "Dúvidas para o advogado", nunca para 🔴.
4. **Sem fonte oficial, sem precedente** — nenhum julgado entra na peça sem ficha conferida em fonte de `lib/fontes-confiaveis.md`. Nunca escreva número de processo, relator, data ou ementa de memória. Precedente se escolhe pela força (`lib/hierarquia-precedentes.md`), depois pela data.
5. **Crítica com correção** — cada fragilidade vem com a redação alternativa pronta; a correção não pode criar afirmação nova sem fonte.
6. **Prazo calculado, não presumido** — termo inicial identificado, regra de contagem e feriados do tribunal informados.
7. **Dados do cliente não saem do caso** — nada de autos, nomes ou números de processo do cliente em repositório, cache ou log. O DataJud serve para conferir precedente citado, não para levantar dados de pessoas.
8. **A decisão é do advogado** — o relatório recomenda; quem assina decide o risco. Sai marcado `STATUS: AGUARDANDO DECISÃO DO ADVOGADO`.

## Formato da entrega

Abra com o **veredito em três linhas** (protocolar ou não; quantos 🔴; quanto tempo leva corrigir) e a **ordem de execução** dos ajustes. Depois, as tabelas. Na auditoria de fidelidade, liste só o que **não** conferiu e informe o total conferido ("41 de 48 citações literais") — relatório curto é relatório lido.

| Quem lê | Entrega |
|---|---|
| Decide se protocola (sócio) | Veredito, 🔴 e ordem de execução |
| Escreveu a peça (associado) | Tudo, com a redação corrigida de cada ponto |
| Está aprendendo (estagiário) | Tudo, explicando por que cada ponto importa, com o artigo de lei |

## Registro (opcional)

`python3 scripts/registrar_evento.py registrar --event revisao_adversarial --case-id CASO-042 --actor "Nome" --payload '{"bloqueantes": 2}'` grava em `evidence/log.jsonl` (fora do Git) uma linha encadeada por SHA-256; `verificar` confere a cadeia. Só registre se o escritório pedir, com identificador interno do caso e sem dados pessoais (`evidence/manifest.md`).

---
**v2.0.0** · derivada de [neimaciel/redator-adversarial](https://github.com/neimaciel/redator-adversarial) (MIT)
