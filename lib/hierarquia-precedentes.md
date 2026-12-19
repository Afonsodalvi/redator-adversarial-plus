# Lib — Força dos precedentes: qual citar primeiro

"Mais aceito" não é o mais repetido em blogs: é o que **obriga** ou **uniformiza**. Escolha pela força; entre iguais, pelo mais recente; entre recentes, pelo mais parecido com o caso.

## Ordem de força (CPC, art. 927)

| Nível | Precedente | Efeito | Como conferir |
|---|---|---|---|
| 1 | STF em controle concentrado (ADI, ADC, ADPF) e súmula vinculante | Vinculante (art. 927, I e II; CF, art. 103-A) | Portal do STF |
| 2 | Recursos extraordinário e especial repetitivos, IAC e IRDR; tese de repercussão geral (STF) | Observância obrigatória (art. 927, III; para a repercussão geral, arts. 1.030, I, e 1.040) | `buscar_jurisprudencia.py temas`; portal do STF |
| 3 | Súmulas do STF (matéria constitucional) e do STJ (infraconstitucional) | Observância obrigatória (art. 927, IV) | Sites do STF e do STJ — conferir se não foi cancelada |
| 4 | Corte Especial, Plenário ou órgão especial do tribunal a que o juízo está vinculado | Observância obrigatória (art. 927, V) | `stj --orgaos corte-especial`; site do tribunal local |
| 5 | Seção do STJ (1ª: público · 2ª: privado · 3ª: penal) | Uniformiza as Turmas; forte | `stj --orgaos segunda-secao` |
| 6 | Turma do STJ, julgado recente e reiterado | Persuasivo | `stj --area privado` |
| 7 | Tribunal local: Câmara do TJ, Turma Recursal | Persuasivo — mas é quem vai julgar | Site do tribunal; `processo` para confirmar que existe |
| 8 | Decisão monocrática, julgado isolado ou antigo | Fraco: só como reforço | — |

O script `stj` já ordena assim: tema/tese → Corte Especial → Seção → Turma, e por data dentro de cada nível.

## Testes de atualidade (um "não" derruba o precedente)

- O tema repetitivo está **cancelado** ou **em revisão**? (o script avisa)
- A súmula foi cancelada ou superada por lei posterior?
- Há julgado mais novo do mesmo órgão, ou de órgão superior, em sentido contrário?
- O acórdão foi reformado em embargos de divergência ou no STF?
- A lei aplicada mudou depois do julgamento?

Tema **afetado** e ainda sem tese não é precedente; verifique se há ordem de suspensão dos processos (CPC, art. 1.037, II).

## Nos Juizados Especiais

- A Turma Recursal julga o recurso inominado: precedente **da própria Turma** e da Turma de Uniformização do estado é o que mais pesa na prática.
- Não cabe recurso especial contra decisão de Turma Recursal (Súmula 203 do STJ); a jurisprudência do STJ entra como orientação e, quando qualificada, deve ser observada.
- Enunciados do FONAJE orientam, não vinculam: cite com número e confira a redação vigente em `cnj.jus.br/enunciados-civeis/`.

## Como usar na peça

- Um precedente forte e recente vale mais que uma lista. No máximo dois ou três por tese.
- Precedente contrário de nível 1 a 4: a peça **enfrenta** — demonstra a distinção ou a superação, que é o que o juiz terá de fazer para não segui-lo (CPC, art. 489, § 1º, VI). Ignorá-lo é 🔴.
- Diga a força no texto: "em recurso repetitivo (Tema ___)", "a Segunda Seção uniformizou".
- Diga a pertinência em uma frase: o que o caso julgado tem em comum com o dos autos.
