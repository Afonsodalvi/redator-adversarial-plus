# Workflow — Pesquisa e conferência de jurisprudência

> Persona: o assessor que vai abrir cada precedente citado. Julgado inexistente, superado ou que diz outra coisa derruba a credibilidade da peça inteira — e pode render multa por litigância de má-fé.

Serve a dois pedidos: **achar** precedentes para uma tese e **conferir** os que a peça já cita. Regra de ouro: **nenhum número de processo, relator, data ou ementa sai da memória.** Tudo vem de uma fonte oficial consultada agora.

## 1. Defina a pergunta antes de buscar

- Qual é a tese, em uma frase? Quais 2 a 4 expressões um ministro usaria na ementa? (ex.: "negativa de embarque", "dever de informação", "culpa exclusiva do consumidor")
- Quem julga a causa? O precedente local (Turma Recursal, Câmara) pesa mais na prática; o qualificado obriga (`lib/hierarquia-precedentes.md`).
- Busque também **contra** a tese. O que o adversário citaria? Se existir, a peça enfrenta — não esconde.

## 2. Busque, do mais forte para o mais fraco

### Caminho A — scripts (máquina com acesso às fontes; teste com `autoteste`)

```bash
python3 scripts/buscar_jurisprudencia.py autoteste
python3 scripts/buscar_jurisprudencia.py temas "transporte aéreo"                 # 1º: há tese obrigatória?
python3 scripts/buscar_jurisprudencia.py stj "negativa de embarque" "dever de informação" --area privado --meses 12
python3 scripts/buscar_jurisprudencia.py stj "overbooking" --orgaos segunda-secao,corte-especial --meses 24
python3 scripts/buscar_jurisprudencia.py processo 0000000-00.0000.0.00.0000      # o julgado citado existe?
```

- `temas`: precedentes qualificados do STJ (repetitivos, IAC). Vem com alerta quando o tema está cancelado, em revisão ou ainda sem tese; mostra o tema de repercussão geral correlato no STF.
- `stj`: ementas dos espelhos de acórdãos, por órgão e mês. O resultado sai ordenado por **força** (tema/tese → Corte Especial → Seção → Turma) e, dentro dela, por **data** (mais recente primeiro). `--area privado|publico|penal|todas`, `--meses N`, `--desde AAAA-MM-DD`, `--classe`, `--relator`, `--qualquer`.
- `processo`: confere no DataJud (CNJ) se um processo de qualquer tribunal existe — classe, órgão, datas, movimentos de julgamento — e valida o dígito verificador (erro de digitação aparece na hora). O DataJud não traz ementa.
- Termos: prefira expressões entre aspas; todos precisam aparecer (use `--qualquer` para "ou"). Sem resultado, troque por sinônimo e aumente `--meses` antes de concluir que não há.

### Caminho B — pesquisa na web restrita a domínios oficiais (sem acesso às fontes, ou para o que os scripts não cobrem)

Use quando o script sair com código 3, e sempre para **STF, TJs, Turmas Recursais, TRFs, TST, súmulas e FONAJE**.

1. Pesquise com a ferramenta de busca limitada aos domínios de `lib/fontes-confiaveis.md` (na ferramenta de busca do Claude: `allowed_domains`). Uma busca por tribunal.
2. Abra a página oficial do julgado (consulta processual, inteiro teor, informativo) e leia a ementa lá.
3. Resultado de portal privado (Jusbrasil, Migalhas, Conjur, blogs, modelos de petição) serve como **pista** do número; nunca como confirmação nem como fonte da citação.
4. Página que pede CAPTCHA ou login: não contorne. Anote "não conferido — conferir à mão" e passe o link ao advogado.

## 3. Ficha de cada precedente (antes de entrar na peça)

| Campo | Exigência |
|---|---|
| Classe e número, com UF quando houver | Conferidos na fonte oficial |
| Órgão julgador e relator | Idem |
| Data do julgamento e da publicação | Idem |
| Trecho citado | Copiado do site do tribunal, literal; ementa cortada leva "[...]" |
| Força | Categoria de `lib/hierarquia-precedentes.md` |
| Atualidade | Tema cancelado ou em revisão? Súmula cancelada? Há julgado posterior do mesmo órgão em sentido contrário? Lei mudou depois? |
| Pertinência | Os fatos do julgado são parecidos com os dos autos? Diga em uma linha o que aproxima e o que distingue |
| Fonte e data da consulta | Link oficial + "consultado em DD/MM/AAAA" + caminho usado (A ou B) |

## 4. Status e consequência

| Status | Critério | No relatório |
|---|---|---|
| ✅ Conferido | Número, órgão, data e trecho batem com a fonte oficial | — |
| 🟡 Parcial | Existe (ex.: confirmado no DataJud), mas o trecho ou o resultado não foi lido no inteiro teor | 🟡 — completar ou parafrasear sem aspas |
| ❌ Não localizado | Nenhuma fonte oficial encontrou | 🟡 — retirar ou substituir; 🔴 se a tese depende dele |
| ⛔ Divergente ou superado | A fonte diz outra coisa, o dígito verificador não confere, ou o entendimento foi cancelado/revisto | 🔴 |

## 5. Como citar

- Prefira **um** precedente forte e recente a cinco fracos. Ordem na peça: qualificado → Seção/Corte Especial → Turma → tribunal local.
- Leia a **ementa inteira**: um item adiante pode servir ao adversário.
- Havendo precedente qualificado contrário, a peça demonstra a distinção ou a superação (a lógica do art. 489, § 1º, VI, do CPC) ou muda de tese.
- Tema afetado e ainda não julgado: verificar se há ordem de suspensão dos processos.

## Saída

Tabela "Jurisprudência" do relatório: precedente → força → status → fonte e data da consulta → providência. Para pesquisa nova, entregue no máximo 5 precedentes, do mais forte ao mais fraco, cada um com a ficha completa e uma frase sobre a pertinência — e diga o que **não** foi encontrado.
