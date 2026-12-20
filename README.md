# redator-adversarial-plus

[![testes](https://github.com/Afonsodalvi/redator-adversarial-plus/actions/workflows/testes.yml/badge.svg)](https://github.com/Afonsodalvi/redator-adversarial-plus/actions/workflows/testes.yml)
![versão](https://img.shields.io/badge/vers%C3%A3o-2.0.0-blue)
![python](https://img.shields.io/badge/python-3.9%2B-blue)
![licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

> **A peça apanha aqui dentro antes de apanhar lá fora.**

Skill para o Claude que **redige e testa peças processuais brasileiras antes do protocolo**. Ela confere cada citação contra os autos, lê a peça como um juiz sobrecarregado e como o melhor advogado da parte contrária, busca e confere jurisprudência em **fontes oficiais** (STJ e CNJ) e calcula o prazo em dias úteis, mostrando a conta.

É uma versão derivada de [neimaciel/redator-adversarial](https://github.com/neimaciel/redator-adversarial) (licença MIT). A seção [De onde veio e o que melhoramos](#5-de-onde-veio-e-o-que-melhoramos) explica o que a original fazia, como as duas foram testadas e o que mudou por causa dos testes.

> ⚖️ **Ferramenta de apoio.** Não substitui a leitura dos autos nem a conferência do advogado, que responde pela peça. Todo precedente deve ser aberto no site do tribunal antes de ser citado. O relatório sempre termina com `STATUS: AGUARDANDO DECISÃO DO ADVOGADO`.

---

## Sumário

1. [O que é e para que serve](#1-o-que-é-e-para-que-serve)
2. [Como funciona](#2-como-funciona)
3. [Os scripts](#3-os-scripts)
4. [Jurisprudência: fontes e critérios](#4-jurisprudência-fontes-e-critérios)
5. [De onde veio e o que melhoramos](#5-de-onde-veio-e-o-que-melhoramos)
6. [Instalação e uso](#6-instalação-e-uso)
7. [Estrutura do repositório](#7-estrutura-do-repositório)
8. [Testes automáticos](#8-testes-automáticos)
9. [Limitações conhecidas](#9-limitações-conhecidas)
10. [Privacidade e LGPD](#10-privacidade-e-lgpd)
11. [Próximos passos](#11-próximos-passos)
12. [Créditos e licença](#12-créditos-e-licença)

---

## 1. O que é e para que serve

### O que é uma skill

Uma *skill* é uma pasta de instruções que o Claude carrega quando a tarefa pede. O `SKILL.md` diz **quando** usar (pela descrição no cabeçalho) e **o que** fazer; os demais arquivos — roteiros de trabalho, listas de referência, modelos de relatório e scripts — só são lidos quando a etapa precisa deles. Assim o Claude segue sempre o mesmo método, em vez de improvisar a cada pedido.

### O que esta skill faz

| Tarefa | Como |
|---|---|
| **Redigir** inicial, contestação, réplica, recurso, contrarrazões | Estrutura síntese → preliminares → mérito → pedidos, com cada fato ligado a um Id/página e cada precedente conferido |
| **Revisar antes do protocolo** | Auditoria de fidelidade aos autos + juiz simulado + adversário simulado + conferência dos precedentes, com relatório por severidade e redação corrigida pronta |
| **Conferir citações** | Script compara letra a letra cada trecho entre aspas com os autos (PDF, DOCX, TXT, MD) |
| **Buscar e conferir jurisprudência** | Script consulta os Dados Abertos do STJ e a API Pública do DataJud (CNJ); o resto, pesquisa na web restrita a domínios oficiais |
| **Calcular prazo** | Script conta dias úteis com feriados nacionais e a suspensão de 20/12 a 20/01, mostrando dia a dia |
| **Registrar o que foi feito** (opcional) | Script grava um log encadeado por SHA-256, para provar depois o que foi revisado, quando e por quem |

Tem regras próprias para **Juizados Especiais Cíveis** (recurso inominado e contrarrazões: prazo, termo inicial, preparo, ausência de recurso adesivo, art. 46 e art. 55 da Lei 9.099/1995).

### Exemplos de pedidos

- "Faz a revisão completa destas contrarrazões antes de protocolar. Os autos estão na pasta `autos/`."
- "Confere se as citações da peça batem com o recurso da outra parte."
- "Tem precedente recente do STJ sobre negativa de embarque por falha no dever de informação? Quero os de maior força."
- "Esse julgado que a outra parte citou existe? REsp/processo nº …"
- "Fui intimado em 17/11. Até quando posso protocolar? O tribunal não teve expediente em 07/12."
- "Revisão rápida — o prazo vence hoje."

---

## 2. Como funciona

### 2.1 Quatro papéis, sempre separados

| Papel | Persona | Pergunta que responde |
|---|---|---|
| **Redator** | O advogado do cliente | Qual é a melhor peça possível? |
| **Auditor dos autos** | O assessor do relator, com os autos abertos ao lado | O que a peça diz sobre os autos e sobre a outra parte é verdade? |
| **Juiz simulado** | Julgador competente, sobrecarregado, sem paciência para retórica | A peça é admissível, clara e fácil de deferir? |
| **Adversário simulado** | O melhor advogado que a parte contrária poderia contratar | Por onde eu derrubaria esta peça? |

As críticas de cada papel saem em blocos próprios, sem elogio diluindo o problema. O Auditor foi acrescentado nesta versão: nos testes, a falha mais grave das peças era afirmar sobre a outra parte algo que os autos desmentem — e nem o juiz nem o adversário simulados da versão original pegavam isso de forma confiável.

### 2.2 O fluxo da revisão completa

```mermaid
flowchart TD
    A[Peça + autos] --> B[Ler os autos<br/>registrar o que foi lido e o que faltou]
    B --> C[conferir_citacoes.py<br/>aspas × autos, letra a letra]
    C --> D[Auditoria de fidelidade<br/>atribuições, absolutos, Ids, datas]
    D --> E[Juiz simulado<br/>admissibilidade, pedidos, coerência]
    E --> F[Adversário simulado<br/>5 melhores ataques + blindagem]
    F --> G[Precedentes citados<br/>buscar_jurisprudencia.py ou web oficial]
    G --> H[calcular_prazo.py<br/>termo inicial e final]
    H --> I[Relatório de fragilidades<br/>+ checklist pré-protocolo]
    I --> J{{Decisão do advogado}}
```

Na **revisão rápida** (prazo vencendo), a skill roda só a conferência mecânica, a auditoria de fidelidade e a conferência dos precedentes, entrega apenas 🔴 e 🟡 e avisa que foi a versão rápida.

### 2.3 Rotas

O `SKILL.md` escolhe o roteiro pelo pedido:

| Pedido | Roteiro |
|---|---|
| "redigir", "minutar" | `workflows/redacao-estruturada.md` |
| "revisão completa", "antes de protocolar" | fluxo completo acima |
| "revisão rápida", prazo vencendo hoje | versão curta |
| "conferir citações", "bate com os autos" | `conferir_citacoes.py` + `workflows/auditoria-fidelidade.md` |
| "buscar jurisprudência", "esse julgado existe?" | `workflows/pesquisa-jurisprudencia.md` |
| "prazo", "até quando" | `calcular_prazo.py` |
| Juizado Especial, recurso inominado, Turma Recursal | + `lib/juizados-especiais.md` |

### 2.4 Escala de severidade (única)

| Nível | Quando | Exemplos |
|---|---|---|
| 🔴 **Bloqueante** | Não protocolar sem corrigir | Intempestividade, preclusão, nulidade; **afirmação falsa sobre os autos**; precedente não localizado ou divergente em que a tese se apoia; tese contrária a precedente qualificado sem distinção; pedido incabível no rito |
| 🟡 **Relevante** | Corrigir se o prazo permitir | Exagero sobre os autos; aspas não literais que mudam o sentido; fato sem Id; ementa sem identificação completa; argumento que arma o adversário |
| ⚪ **Cosmético** | Opcional | Forma, remissão de página, estilo |

Na dúvida entre dois níveis, vale o mais alto, com a justificativa. Na versão original, a escala aparecia de formas diferentes em cada arquivo e o mesmo defeito saiu 🟡 numa execução e 🔴 em outra; agora há uma escala só, no `SKILL.md`, que prevalece sobre o resto.

### 2.5 Princípios

1. **Papéis separados.**
2. **Fidelidade aos autos** — toda citação e toda afirmação sobre o que a outra parte ou a decisão disse é conferida na fonte. Absolutos ("nunca", "sequer", "expressamente") só ficam se os autos sustentam.
3. **Sem prova, sem fragilidade** — cada apontamento traz a página da peça e o trecho dos autos ou o dispositivo que o sustenta. O que não der para confirmar vai para "Dúvidas para o advogado", nunca para 🔴.
4. **Sem fonte oficial, sem precedente** — número, relator, data e ementa nunca saem da memória do modelo.
5. **Crítica com correção** — cada fragilidade vem com a redação alternativa pronta, sem inventar fato novo.
6. **Prazo calculado, não presumido.**
7. **Dados do cliente não saem do caso.**
8. **A decisão é do advogado.**

### 2.6 O relatório

O modelo está em `templates/relatorio-fragilidades.md`. A ordem foi pensada para quem vai protocolar hoje:

1. **Veredito em três linhas** — protocolar ou não; quantos 🔴/🟡/⚪; tempo para corrigir.
2. **Ordem de execução** dos ajustes, com minutos estimados.
3. Tabelas de 🔴, 🟡 e ⚪, cada linha com página, prova e redação corrigida.
4. **Auditoria de fidelidade** — só o que não conferiu, com o total ("conferidas 52; 45 ✅").
5. **Jurisprudência** — precedente, força, status (✅ 🟡 ❌ ⛔), fonte oficial e data da consulta.
6. Os **5 ataques** do adversário, com a blindagem redigida.
7. **Dúvidas para o advogado** e **o que está sólido (não mexer)**.
8. Parecer final + `STATUS: AGUARDANDO DECISÃO DO ADVOGADO`.

O nível de detalhe se ajusta a quem lê: o sócio que decide recebe veredito, 🔴 e ordem de execução; quem escreveu a peça recebe tudo com a correção pronta; o estagiário recebe também o porquê de cada ponto, com o artigo de lei.

---

## 3. Os scripts

Quatro scripts em Python 3.9+, **só com a biblioteca padrão** — não há nada para instalar com `pip`. Eles existem para o que um modelo de linguagem faz mal: comparar texto letra a letra, contar dias e consultar bases oficiais. Todos aceitam `--json` (exceto o de registro) e `--help`.

### 3.1 `conferir_citacoes.py` — aspas da peça × autos

```bash
python3 scripts/conferir_citacoes.py peca.pdf --autos pasta_dos_autos/
python3 scripts/conferir_citacoes.py peca.docx --autos recurso.pdf sentenca.pdf --json
```

**Como funciona:**

1. Lê a peça e os autos (PDF via `pdftotext`, DOCX direto do XML, TXT/MD). No PDF, guarda a página de cada trecho e remove cabeçalhos, rodapés e numeração que se repetem no topo e no pé das páginas.
2. Extrai todo trecho entre aspas (retas ou curvas). Se houver `[...]`, confere cada pedaço separadamente.
3. Procura cada trecho nos autos ignorando caixa, acentos, pontuação e quebras de linha.
4. Se não acha literal, procura o trecho mais parecido, palavra a palavra, e mede a semelhança.
5. Lista as frases da peça com termos absolutos ("sequer", "jamais", "único", "não menciona", "expressamente", "incontroverso"…) — é o roteiro da conferência manual.

**Resultado** (exemplo com os dados fictícios de `tests/fixtures`):

```text
**5 trechos entre aspas:** 3 literais · 1 quase literais · 1 não localizados nos autos fornecidos.

| Pág. da peça | Trecho entre aspas | Resultado | Onde | Texto da fonte |
|---|---|---|---|---|
| 1 | “limitação aos valores efetivamente comprovados” | ✏️ quase literal (80%) | autos_recurso.txt, pág. 4 | …se que a condenação seja limitada aos valores efetivamente comprovados… |
| 2 | “o consumidor confessou a culpa” | ❔ não localizado | — | — |

## Frases com termos absolutos (2) — conferir à mão na fonte
| 2 | sequer | O recurso sequer menciona a gravação da ligação. |
```

| Símbolo | Significa | O que fazer |
|---|---|---|
| ✅ literal | O trecho existe, com arquivo e página | Conferir só **quem** disse e o Id citado |
| ✏️ quase literal | Existe algo parecido, mas as aspas não são fiéis | Corrigir as aspas ou virar paráfrase |
| ❔ não localizado | Não está nos autos fornecidos | Lei e jurisprudência: conferir na fonte oficial. Documento faltando: pedir. Nada disso: a citação não existe |

**O que ele não faz:** não sabe se a frase foi atribuída à parte certa nem se uma paráfrase é fiel. Isso continua com o Auditor (`workflows/auditoria-fidelidade.md`). Por que ele importa: nos testes, **todos os revisores** — com a skill original, sem skill e com a versão melhorada — deixaram passar uma citação entre aspas que não era literal. O script a encontra em menos de um segundo.

### 3.2 `buscar_jurisprudencia.py` — precedentes em fontes oficiais

```bash
python3 scripts/buscar_jurisprudencia.py autoteste                         # esta máquina alcança as fontes?
python3 scripts/buscar_jurisprudencia.py temas "transporte aéreo"          # há tema repetitivo?
python3 scripts/buscar_jurisprudencia.py temas --numero 1234               # um tema pelo número
python3 scripts/buscar_jurisprudencia.py stj "negativa de embarque" "dever de informação" --meses 12
python3 scripts/buscar_jurisprudencia.py stj "overbooking" --orgaos segunda-secao,corte-especial --meses 24
python3 scripts/buscar_jurisprudencia.py processo 0000000-00.0000.0.00.0000  # o processo existe?
python3 scripts/buscar_jurisprudencia.py processo 0000000-00.0000.0.00.0000 --so-digito  # só o dígito, sem rede
```

| Subcomando | Fonte | O que devolve |
|---|---|---|
| `stj` | Dados Abertos do STJ — espelhos de acórdãos, um arquivo por órgão e mês | Acórdãos cuja ementa/tese contém **todos** os termos (ou qualquer um, com `--qualquer`), ordenados por **força** e depois por **data**, com citação formatada, registro e link para conferir |
| `temas` | Dados Abertos do STJ — precedentes qualificados | Temas repetitivos/IAC com a questão, a tese firmada, a situação e **alerta** se o tema está cancelado, em revisão ou ainda sem tese |
| `processo` | API Pública do DataJud (CNJ) — todos os tribunais | Se o processo existe: classe, órgão julgador, assuntos, datas e movimentos de julgamento; valida o dígito verificador |
| `autoteste` | As duas fontes | Se a máquina alcança cada uma |

Filtros do `stj`: `--area privado|publico|penal|todas` (padrão `privado`: Corte Especial, 2ª Seção, 3ª e 4ª Turmas), `--orgaos`, `--meses` (padrão 6 arquivos mensais por órgão), `--desde AAAA-MM-DD`, `--classe REsp`, `--relator`, `--max`.

**Resultado** (exemplo com os dados fictícios dos testes):

```text
STJ — 4 acórdão(s) com os termos ['transporte aéreo', 'dever de informação'] em 8 arquivo(s) mensal(is).
Ordem: força do precedente, depois data do julgamento (mais recente primeiro).

1. STJ, REsp 9.100.010, Rel. Min. Sicrano Fictício, Segunda Seção, j. 09/09/2026, DJEN 15/09/2026
   Força: precedente qualificado (tema/tese): observância obrigatória (CPC, art. 927, III)
   Tema: Tema Repetitivo 9999
   Registro 2025/0900010-0 · conferir: https://processo.stj.jus.br/processo/pesquisa/?tipoPesquisa=...

2. STJ, EREsp 9.100.011, Rel. Min. Beltrano Fictício, Segunda Seção, j. 11/11/2026, DJEN 20/11/2026
   Força: Seção (uniformiza as Turmas)

3. STJ, REsp 9.100.001, Rel. Min. Fulana de Tal Fictícia, Terceira Turma, j. 27/10/2026, DJEN 03/11/2026
   Força: Turma (persuasivo)
```

```text
2. Tema Repetitivo 9997 — SEGUNDA SEÇÃO — situação: Cancelado
   ⚠ CANCELADO: não citar como precedente vigente
3. Tema Repetitivo 9998 — SEGUNDA SEÇÃO — situação: Afetado
   ⚠ sem tese firmada (afetado/pendente): não é precedente ainda; ver se há suspensão de processos
```

```text
Processo 0000001-74.2024.8.08.0024
  Dígito verificador: confere.
  Fonte: API Pública do DataJud (CNJ) — tribunal consultado: TJES
  [1] grau TR · Recurso Inominado Cível · TURMA RECURSAL FICTÍCIA
      ⚖ 10/06/2025 Provimento
      ⚖ 20/07/2025 Trânsito em julgado
  ✅ O processo EXISTE. O DataJud traz metadados, não a ementa: confira ... no site do tribunal, antes de citar.
```

**Segurança:** o script só fala com dois endereços — `api-publica.datajud.cnj.jus.br` e `dadosabertos.web.stj.jus.br` —, só por HTTPS; qualquer outro é recusado (há teste para isso). Os arquivos do STJ ficam em cache em `~/.cache/redator-adversarial-plus` (alguns MB por órgão e mês; muda com `--cache` ou `REDATOR_CACHE`).

**Códigos de saída:** `0` ok · `2` não encontrado ou número inválido · `3` a fonte não respondeu (a skill passa então para a pesquisa na web em domínios oficiais).

### 3.3 `calcular_prazo.py` — prazo com a conta à vista

```bash
python3 scripts/calcular_prazo.py --ciencia 2026-11-17 --dias 10
python3 scripts/calcular_prazo.py --disponibilizacao 2026-11-16 --dias 10          # DJe: publica no dia útil seguinte
python3 scripts/calcular_prazo.py --ciencia 01/12/2026 --dias 10 --feriados 2026-12-07:"Ponto facultativo"
python3 scripts/calcular_prazo.py --ciencia 2026-03-06 --dias 15 --corridos
```

```text
TERMO FINAL: 02/12/2026 (quarta) — 10 dias úteis
Marco (ciência/publicação): 17/11/2026. A contagem começa em 18/11/2026.

Dias contados:
    1. 18/11/2026 (quarta)
    2. 19/11/2026 (quinta)
    3. 23/11/2026 (segunda)
    ...
   10. 02/12/2026 (quarta)

Dias não contados (além de sábados e domingos):
  20/11/2026: Consciência Negra
```

| Regra | Base |
|---|---|
| Exclui o dia do começo, inclui o do vencimento | CPC, art. 224 |
| Prazo em dias conta só dias úteis | CPC, art. 219; Lei 9.099/1995, art. 12-A |
| Publicação = 1º dia útil após a disponibilização no Diário | CPC, art. 224, § 2º |
| Suspensão de 20/12 a 20/01 | CPC, art. 220 |
| Vencimento em dia sem expediente prorroga (dias corridos) | CPC, art. 224, § 1º |

Já conhece os feriados nacionais, a Sexta-feira Santa (calcula a Páscoa) e o Dia da Justiça (8/12). **Avisa** quando Carnaval, Quarta-feira de Cinzas, Quinta-feira Santa ou Corpus Christi caem dentro do prazo, porque muitos tribunais não têm expediente nesses dias. Feriados estaduais, municipais e suspensões de expediente entram com `--feriados`; um dia do calendário-base em que o tribunal funcionou sai com `--ignorar`.

O termo inicial vem do **expediente de intimação**, não de suposição. Se não houve intimação, a skill diz que o prazo não começou (e lembra que ato antes do prazo é tempestivo — CPC, art. 218, § 4º).

### 3.4 `registrar_evento.py` — registro encadeado (opcional)

```bash
python3 scripts/registrar_evento.py registrar --event revisao_adversarial --case-id CASO-042 \
    --actor "Nome" --payload '{"bloqueantes": 2, "parecer": "corrigir e protocolar"}'
python3 scripts/registrar_evento.py verificar
# ✅ cadeia íntegra (2 registro(s)) em evidence/log.jsonl
```

Cada linha de `evidence/log.jsonl` guarda o SHA-256 da anterior; se alguém altera ou apaga uma linha do meio, `verificar` aponta qual. O script se recusa a acrescentar a um log corrompido. Serve para mostrar, numa discussão de responsabilidade profissional, que o prazo foi conferido e a revisão foi feita. O log fica fora do Git e não deve ter dados pessoais (use um identificador interno do caso). Detalhes em `evidence/manifest.md`.

---

## 4. Jurisprudência: fontes e critérios

O pedido que originou esta versão foi: *buscar em fontes confiáveis as jurisprudências mais recentes e também as mais aceitas*. A resposta tem três partes: **onde** buscar, **como ordenar** e **como saber se ainda vale**.

### 4.1 Onde buscar: dois caminhos

```mermaid
flowchart LR
    Q[Tese ou precedente citado] --> A{Máquina alcança<br/>as fontes oficiais?<br/>autoteste}
    A -- sim --> S[Caminho A: scripts<br/>temas → stj → processo]
    A -- não --> W[Caminho B: pesquisa na web<br/>só em domínios oficiais]
    S --> F[Ficha do precedente]
    W --> F
    F --> L[Abrir no site do tribunal<br/>e copiar a ementa de lá]
```

| Caminho | Quando | Cobre |
|---|---|---|
| **A — scripts** | Máquina com acesso às fontes (ex.: Claude Code no seu computador) | STJ (acórdãos e temas) e existência de processos de qualquer tribunal |
| **B — web restrita** | Script sai com código 3 (ex.: ambiente em nuvem com lista de domínios), e sempre para STF, TJs, Turmas Recursais, súmulas e FONAJE | Busca limitada aos domínios de `lib/fontes-confiaveis.md` (`stj.jus.br`, `stf.jus.br`, `cnj.jus.br`, `tjXX.jus.br`, `planalto.gov.br`…) |

O relatório sempre diz qual caminho foi usado.

**Por que não há "raspagem" das páginas de pesquisa?** As pesquisas de jurisprudência do STJ (SCON), do STF e dos TJs têm proteção contra robôs (CAPTCHA, bloqueio de acesso automatizado). Contornar isso não é uma opção: viola as regras dos sites e quebra a qualquer mudança. Em vez disso, a skill usa o que os próprios órgãos publicam **para uso automatizado** — os Dados Abertos do STJ (licença CC-BY) e a API Pública do DataJud —, e para o resto, a busca comum restrita a domínios oficiais. Página que pede CAPTCHA ou login vira "não conferido — conferir à mão", com o link para o advogado.

**O que não confirma nada:** portais privados (Jusbrasil, Migalhas, Conjur, vLex, sites de modelos), ementa copiada de outra peça ou de resposta de IA, e a memória do modelo. Servem, no máximo, de pista para achar o número.

### 4.2 Como ordenar: força antes de data

"Mais aceito" não é o mais repetido em blogs: é o que **obriga** ou **uniformiza**. A ordem segue o art. 927 do CPC (`lib/hierarquia-precedentes.md`):

| Nível | Precedente | Efeito |
|---|---|---|
| 1 | STF em controle concentrado; súmula vinculante | Vinculante |
| 2 | Repetitivos (STJ/STF), IAC, IRDR; tese de repercussão geral | Observância obrigatória |
| 3 | Súmulas do STF e do STJ | Observância obrigatória |
| 4 | Corte Especial / Plenário / órgão especial | Observância obrigatória pelos vinculados |
| 5 | Seção do STJ | Uniformiza as Turmas |
| 6 | Turma do STJ, julgado recente e reiterado | Persuasivo |
| 7 | Câmara do TJ, Turma Recursal | Persuasivo — mas é quem vai julgar |
| 8 | Monocrática, julgado isolado ou antigo | Só reforço |

O script `stj` já ordena assim (tema/tese → Corte Especial → Seção → Turma, lendo o órgão do próprio acórdão) e, dentro de cada nível, do mais recente para o mais antigo. Nos Juizados, o precedente da própria Turma Recursal pesa muito na prática, e os enunciados do FONAJE orientam sem vincular.

### 4.3 Como saber se ainda vale

Antes de citar, cada precedente passa pelos testes de atualidade: tema cancelado ou em revisão? (o script avisa) · súmula cancelada? · julgado mais novo do mesmo órgão em sentido contrário? · reformado em embargos de divergência ou no STF? · a lei mudou depois? Tema afetado e ainda sem tese **não é precedente** — verifique se há ordem de suspensão dos processos.

Precedente qualificado **contrário** à tese não se esconde: a peça demonstra a distinção ou a superação, ou muda de tese. Ignorá-lo é 🔴.

### 4.4 A ficha de cada precedente

| Campo | Exigência |
|---|---|
| Classe, número, órgão, relator, datas | Conferidos na fonte oficial |
| Trecho citado | Copiado do site do tribunal, literal |
| Força | Nível da tabela acima |
| Atualidade | Testes acima |
| Pertinência | Uma linha: o que aproxima e o que distingue os fatos |
| Fonte e data da consulta | Link oficial + data + caminho (A ou B) |

| Status | Consequência |
|---|---|
| ✅ Conferido | — |
| 🟡 Parcial (ex.: existe no DataJud, mas a ementa não foi lida) | Completar ou parafrasear sem aspas |
| ❌ Não localizado | Retirar ou substituir; 🔴 se a tese depende dele |
| ⛔ Divergente, superado ou com dígito verificador inválido | 🔴 |

---

## 5. De onde veio e o que melhoramos

### 5.1 A base: `neimaciel/redator-adversarial` v1.0.0

A skill original, de Nei Maciel (MIT, julho de 2026), trouxe a ideia central que mantivemos: **testar a peça com personas adversárias antes do protocolo**. Ela tinha:

- `SKILL.md` com despachante de rotas e detecção de papel (sócio, associado, estagiário);
- três personas: redator, juiz simulado, adversário simulado;
- workflows de redação estruturada, simulação do juiz e do adversário;
- biblioteca de fragilidades recorrentes por tipo de peça;
- modelos de relatório de fragilidades e de checklist pré-protocolo;
- descrição de um registro de evidências encadeado por hash.

Pontos fracos encontrados na leitura, antes de qualquer teste:

| Ponto | Consequência |
|---|---|
| Dependia de três skills que **não vinham no repositório** (`jurisprudencia-verificada`, `prazo-sentinel`, `relatorio-cliente`) | Sem elas, jurisprudência e prazo simplesmente não eram conferidos |
| O registro por hash era só descrito, **sem código** | O modelo teria de "calcular" SHA-256 de cabeça, o que não é confiável |
| Nenhum passo conferia o que a peça diz **sobre os autos** | O defeito mais perigoso de uma peça de resposta ficava sem dono |
| Escala de severidade descrita de formas diferentes em cada arquivo | Classificação inconsistente entre execuções |
| Cabeçalho com um campo (`argument-hint`) que o validador de skills não aceita | Pacote recusado em alguns ambientes |

### 5.2 Auditoria de segurança do repositório original

Antes de usar, o repositório foi auditado: 12 arquivos de texto (Markdown), um único commit, licença MIT, **nenhum script, executável, link encurtado ou instrução escondida** para o modelo. Seguro para uso. Esta versão mantém o mesmo cuidado: os scripts usam só a biblioteca padrão do Python, falam só com dois endereços oficiais fixos no código e não executam nada baixado.

### 5.3 Como testamos

Para não decidir "no olho" se a skill era boa, fizemos um **teste cego com gabarito pré-registrado**:

- **Material:** contrarrazões reais a recurso inominado em Juizado Especial Cível (16 páginas), com os autos reconstruídos (recurso, sentença, contestação, réplica, reclamação administrativa, movimentação). Os dados do caso **não estão neste repositório**.
- **Gabarito:** antes de ver qualquer resultado, listamos 17 defeitos conhecidos da peça, com peso por gravidade (crítico = 3, relevante = 2, menor = 1; total 26 pontos). Entre eles: duas afirmações falsas sobre o que o recurso da outra parte dizia (críticas), exageros e absolutos sem base, ementa transcrita sem identificar o julgado, citação incompleta, aspas não literais, data e remissão de página erradas, precedente de TJ sem fonte verificável e tempestividade só afirmada, sem termo inicial.
- **Execução:** revisores independentes (instâncias do Claude sem acesso umas às outras nem ao gabarito), com o mesmo material, em cinco condições.

| Execução | Condição | Pontos | Bloqueantes 🔴 | Parecer |
|---|---|---|---|---|
| A | Skill **original**, peça original | 21 / 26 (81%) | 0 | "Protocolar, com ressalvas" |
| B | **Sem skill**, peça original | 21,5 / 26 (83%) | 5 itens "alta" | "Pode protocolar depois de resolver os 5" |
| E | Skill **melhorada (v1.1)**, peça original | **25 / 26 (96%)** | 3 | "Não protocolar a versão atual; corrigir os 🔴" |
| C | Skill original, peça **já revisada** | — | 1 (precedente não verificado) | Sem falso positivo |
| D | Sem skill, peça **já revisada** | — | 1 (precedente não verificado) | Sem falso positivo |

As execuções C e D mediram **precisão**: na peça já corrigida, o único problema remanescente conhecido (um precedente de TJ ainda não conferido) foi apontado pelas duas, sem inventar defeitos.

### 5.4 O que o teste mostrou

1. **A skill original não superou o revisor sem skill** (81% × 83%) e, pior, mandou **protocolar** uma peça com duas afirmações falsas sobre os autos — classificou como 🟡 o que o relator desmentiria abrindo o recurso.
2. **A falha não era de inteligência, era de método:** faltava um passo dedicado a conferir a peça contra os autos e uma regra clara de que afirmação falsa sobre os autos é 🔴.
3. **Severidade inconsistente:** o mesmo tipo de defeito mudou de nível entre execuções.
4. **Jurisprudência e prazo ficavam no ar** porque as skills de apoio não existiam.
5. **Um defeito ninguém pegou:** aspas em um trecho que não era literal. Leitura humana (ou de modelo) passa por cima; comparação mecânica, não. Daí o `conferir_citacoes.py`.
6. **Custo:** a v1.1 levou cerca de 25 minutos contra 18 da original, e o relatório saiu duas vezes mais longo — o que levou, na v2.0, ao relatório que lista só o que não conferiu e à rota de revisão rápida.

**Ressalva honesta:** foi um único caso (n = 1), e a v1.1 foi escrita depois de ver os testes A a D naquele mesmo caso. O resultado é um bom sinal, não uma prova. A v2.0 ainda não repetiu o teste cego (ver [Próximos passos](#11-próximos-passos)).

### 5.5 O que mudou

| Problema encontrado | Mudança | Versão |
|---|---|---|
| Ninguém conferia o que a peça diz sobre os autos | Novo papel **Auditor dos autos** e `workflows/auditoria-fidelidade.md`; afirmação falsa sobre os autos é 🔴 | 1.1 |
| Severidade inconsistente | **Escala única** no `SKILL.md`, que prevalece sobre os workflows; na dúvida, o nível mais alto | 1.1 |
| Apontamentos sem prova e falsos positivos possíveis | Regra **"sem prova, sem fragilidade"**; o não confirmado vai para "Dúvidas para o advogado" | 1.1 |
| Regras de Juizados ausentes | `lib/juizados-especiais.md` (prazo, termo inicial, preparo, recurso adesivo, art. 46, art. 55) | 1.1 |
| Relatório difícil de usar no dia do protocolo | Veredito em três linhas + ordem de execução no topo; seções "Dúvidas" e "O que está sólido" | 1.1 |
| Juiz e adversário simulados rasos | Contradição interna, credibilidade, nexo causal e culpa concorrente, ementa inteira dos precedentes citados, inovação recursal | 1.1 |
| Aspas não literais passavam por todos | Script **`conferir_citacoes.py`** | 2.0 |
| Dependência de `jurisprudencia-verificada` (ausente) | Script **`buscar_jurisprudencia.py`** + `workflows/pesquisa-jurisprudencia.md` + `lib/fontes-confiaveis.md` + `lib/hierarquia-precedentes.md` | 2.0 |
| Pedido de "mais recentes e mais aceitas" | Ordenação por **força** (art. 927 do CPC) e depois por **data**; alertas de tema cancelado/em revisão/sem tese | 2.0 |
| Dependência de `prazo-sentinel` (ausente) | Script **`calcular_prazo.py`**, com a conta dia a dia | 2.0 |
| Registro por hash sem código | Script **`registrar_evento.py`** | 2.0 |
| Tese contrária a precedente qualificado sem tratamento | Passa a ser 🔴 se não houver distinção | 2.0 |
| Relatório longo demais | Auditoria lista só o que não conferiu + total; rota de revisão rápida | 2.0 |
| Cabeçalho rejeitado pelo validador | Cabeçalho válido (`name`, `description`, `license`) | 1.1 |
| Sem testes | 56 testes automáticos + integração contínua (GitHub Actions) | 2.0 |

O histórico completo está no [`CHANGELOG.md`](CHANGELOG.md).

---

## 6. Instalação e uso

### Requisitos

- Python 3.9 ou mais novo (já vem no macOS e na maioria das distribuições Linux).
- Para ler PDF: `pdftotext` — `brew install poppler` (macOS) ou `sudo apt install poppler-utils` (Linux).
- Nenhuma biblioteca Python adicional.

### Claude Code

```bash
# skill pessoal (vale para todos os projetos)
git clone https://github.com/Afonsodalvi/redator-adversarial-plus.git ~/.claude/skills/redator-adversarial-plus

# ou skill de um projeto específico
git clone https://github.com/Afonsodalvi/redator-adversarial-plus.git .claude/skills/redator-adversarial-plus
```

Depois, teste o acesso às fontes uma vez:

```bash
cd ~/.claude/skills/redator-adversarial-plus
python3 scripts/buscar_jurisprudencia.py autoteste
```

### App do Claude

```bash
bash empacotar.sh     # gera dist/redator-adversarial-plus.skill
```

Adicione o arquivo `.skill` às suas skills nas configurações do Claude, se o seu plano e a sua organização permitirem. No app, os scripts rodam no ambiente em nuvem do Claude, que pode não alcançar os servidores do STJ e do CNJ; nesse caso a skill usa sozinha o caminho B (pesquisa na web em domínios oficiais) e avisa no relatório.

### Uso

Basta pedir em linguagem natural (veja os [exemplos](#exemplos-de-pedidos)). Para revisão, entregue **a peça e os autos** — a decisão atacada, a peça a que se responde e os documentos citados. Sem os autos, a auditoria sai como "não conferida", nunca presumida correta.

### Variáveis de ambiente (opcionais)

| Variável | Uso |
|---|---|
| `DATAJUD_API_KEY` | Chave do DataJud, se a chave pública embutida deixar de valer (a vigente fica na página de acesso da API Pública do DataJud, no site do CNJ) |
| `REDATOR_CACHE` | Pasta do cache dos arquivos do STJ (padrão `~/.cache/redator-adversarial-plus`) |

---

## 7. Estrutura do repositório

```text
redator-adversarial-plus/
├── SKILL.md                          # instruções da skill: rotas, severidade, princípios, entrega
├── workflows/
│   ├── redacao-estruturada.md        # como redigir
│   ├── auditoria-fidelidade.md       # conferir a peça contra os autos
│   ├── simulacao-juiz.md             # leitura do julgador
│   ├── simulacao-adversario.md       # os 5 melhores ataques
│   └── pesquisa-jurisprudencia.md    # caminhos A e B, ficha, status
├── lib/
│   ├── fontes-confiaveis.md          # o que confirma e o que não confirma
│   ├── hierarquia-precedentes.md     # força dos precedentes (CPC, art. 927)
│   ├── verificacao-jurisprudencia.md # roteiro curto para precedentes já citados
│   ├── juizados-especiais.md         # Lei 9.099/1995: recurso inominado e contrarrazões
│   └── fragilidades-recorrentes.md   # defeitos clássicos por tipo de peça
├── templates/
│   ├── relatorio-fragilidades.md
│   └── checklist-pre-protocolo.md
├── scripts/
│   ├── conferir_citacoes.py
│   ├── buscar_jurisprudencia.py
│   ├── calcular_prazo.py
│   └── registrar_evento.py
├── evidence/manifest.md              # formato do registro (o log em si fica fora do Git)
├── tests/                            # 56 testes, dados fictícios, rede simulada
├── empacotar.sh                      # gera o .skill para o app do Claude
├── .github/workflows/testes.yml      # roda os testes a cada push
├── CHANGELOG.md
└── LICENSE
```

---

## 8. Testes automáticos

```bash
python3 -m unittest discover -s tests -t . -v
```

- **56 testes**, sem rede e sem dependências; rodam a cada push no GitHub Actions (Python 3.9 e 3.13); foram conferidos também em 3.10 e 3.12.
- A rede é **simulada** com arquivos de `tests/fixtures` que reproduzem o formato das fontes oficiais — com **dados inventados** (processos, ministros e ementas fictícios).
- Cobrem: dígito verificador da numeração única do CNJ e mapeamento para o tribunal; bloqueio de endereços fora da lista; respostas do DataJud (encontrado, vazio, chave recusada); pesquisa no STJ (ordem por força e data, acentos, filtros, cache, falha de rede); temas (alertas, CSV com vírgula ou ponto e vírgula, UTF-8 ou Latin-1, arquivo de dicionário com o mesmo nome); conferência de citações (literal, quase literal, inexistente, reticências, DOCX, cabeçalho de PDF, abreviaturas); prazos (feriados, Páscoa, recesso, Carnaval, dias corridos); integridade do log.

---

## 9. Limitações conhecidas

- **Fontes ao vivo ainda não exercitadas no desenvolvimento.** O ambiente em que a v2.0 foi escrita não tinha acesso aos servidores do STJ e do CNJ; os formatos vieram da documentação e de arquivos oficiais lidos em dezembro de 2026. Rode `autoteste` antes de confiar e abra uma issue se algo falhar.
- **Dados Abertos do STJ:** só acórdãos (sem decisões monocráticas), sem a UF de origem e sem indicar se o julgado foi superado. A pesquisa é por palavras na ementa, não semântica — sinônimos importam.
- **DataJud:** confirma que o processo existe, mas não traz ementa nem inteiro teor; processos sigilosos não aparecem; a base pode ter atraso.
- **STF e tribunais locais:** sem acesso programático aberto equivalente; dependem do caminho B.
- **Chave do DataJud:** é pública e divulgada pelo CNJ, mas pode mudar (use `DATAJUD_API_KEY`).
- **Conferência de citações:** PDF escaneado sem camada de texto precisa de OCR antes; o script não julga paráfrases nem atribuição.
- **Prazo:** feriados locais e suspensões de expediente precisam ser informados; confira sempre com o prazo do sistema do tribunal.
- **Avaliação:** um único caso de teste (n = 1) e nenhum teste cego da v2.0 ainda.

---

## 10. Privacidade e LGPD

- **Nunca** suba autos, peças de clientes ou `evidence/log.jsonl` para o repositório. O `.gitignore` já barra `casos/`, `clientes/`, `autos/`, `saidas/` e o log.
- `tests/fixtures` só aceita dados fictícios.
- Os scripts de conferência e de prazo não usam rede; o de jurisprudência envia aos servidores oficiais apenas os **termos de pesquisa** ou o **número do processo** consultado.
- O DataJud serve para conferir precedente citado; os termos de uso da API vedam a coleta de dados pessoais.
- O registro de eventos usa identificador interno do caso, nunca o nome do cliente.

---

## 11. Próximos passos

- [ ] Rodar `autoteste` e as três consultas reais (`temas`, `stj`, `processo`) numa máquina com acesso, e ajustar se o formato das fontes divergir.
- [ ] Repetir o teste cego com a v2.0 em **outros casos** (tipos de peça e tribunais diferentes), com gabarito pré-registrado.
- [ ] Calendários de feriados por tribunal (começando pelo TJES), como arquivos opcionais.
- [ ] Avaliar fontes abertas do STF e de TJs que publiquem jurisprudência para uso automatizado.
- [ ] OCR opcional para autos escaneados.

Sugestões e correções são bem-vindas por issue ou pull request. Inclua sempre dados fictícios.

---

## 12. Créditos e licença

- **Obra original:** [redator-adversarial](https://github.com/neimaciel/redator-adversarial), de Nei Maciel ([neimaciel](https://github.com/neimaciel)) — licença MIT.
- **Versão derivada (`-plus`):** Afonso Dalvi ([Afonsodalvi](https://github.com/Afonsodalvi)), com o Claude.
- **Fontes de dados:** Portal de Dados Abertos do STJ (licença CC-BY) e API Pública do DataJud (CNJ).

Distribuído sob a licença MIT — veja [`LICENSE`](LICENSE). A licença cobre o código e os textos da skill; não transforma a ferramenta em parecer jurídico. A responsabilidade pela peça é de quem a assina.
