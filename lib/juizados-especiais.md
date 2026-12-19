# Lib — Juizados Especiais Cíveis (Lei 9.099/1995): recurso inominado e contrarrazões

Conferir sempre o texto vigente da lei e os enunciados do FONAJE antes de citar; esta lista orienta a revisão, não substitui a fonte.

## Prazos e admissibilidade

| Ponto | Regra | O que checar na peça |
|---|---|---|
| Recurso inominado | 10 dias da ciência da sentença (art. 42) | Termo inicial e final indicados |
| Contrarrazões | 10 dias **a partir da intimação** do recorrido (art. 42, § 2º) | Houve expediente de intimação? Se não, dizer que o prazo não começou |
| Contagem | Dias úteis (art. 12-A) | Feriados forenses e suspensões do tribunal — `python3 scripts/calcular_prazo.py --ciencia AAAA-MM-DD --dias 10 --feriados ...` |
| Ato antes do prazo | Tempestivo (CPC, art. 218, § 4º) | Útil quando a intimação ainda não foi expedida |
| Preparo | Em até 48 h da interposição, sob pena de deserção (art. 42, § 1º) | Guia + comprovante + valor; em contrarrazões, pedir que se certifique |
| Recurso adesivo | Não cabe no JEC (FONAJE, Enunciado 88) | Contrarrazões **não podem pedir reforma** a favor do recorrido |
| Incapaz | Não pode ser parte (art. 8º) | Polo ativo depois da sentença |

## Julgamento na Turma Recursal

| Ponto | Regra | Uso na peça |
|---|---|---|
| Confirmação da sentença | Súmula do julgamento serve de acórdão (art. 46) | Pedir manutenção "por seus próprios fundamentos" |
| Honorários | Só o recorrente vencido paga, entre 10% e 20% (art. 55) | Pedido nas contrarrazões |
| Dialeticidade | Recurso deve atacar os fundamentos da sentença (CPC, arts. 932, III, e 1.010, II-III, aplicados subsidiariamente) | Preliminar de não conhecimento parcial: só onde o recurso realmente não enfrenta o fundamento, conferido pela auditoria de fidelidade |
| Interesse recursal | Pedido subsidiário que a sentença já concedeu | Não conhecimento nesse capítulo, com transcrição dos dois trechos |

## Fragilidades típicas de contrarrazões

- Atribuir ao recurso o que ele não diz, ou negar o que ele diz (a mais perigosa: rodar `auditoria-fidelidade`)
- Tempestividade afirmada sem termo inicial
- Pedido de reforma em contrarrazões (incabível)
- Ementa transcrita sem número do processo, órgão, relator e data
- Repetir a inicial em vez de responder capítulo por capítulo do recurso
