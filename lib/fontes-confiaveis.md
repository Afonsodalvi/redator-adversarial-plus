# Lib — Fontes confiáveis de jurisprudência e legislação

Só estas fontes **confirmam** um precedente ou um texto de lei. Qualquer outra serve, no máximo, de pista.

## Com acesso programático (usadas por `scripts/buscar_jurisprudencia.py`)

| Fonte | Endereço | O que traz | Limite |
|---|---|---|---|
| API Pública do DataJud (CNJ) | `api-publica.datajud.cnj.jus.br` | Metadados de processos de todos os tribunais: classe, órgão julgador, assuntos, movimentos | Não traz ementa nem inteiro teor; a base pode estar atrasada; processo sigiloso não aparece |
| Dados Abertos do STJ | `dadosabertos.web.stj.jus.br` | Espelhos de acórdãos (ementa, relator, órgão, datas, tese, tema) por órgão e mês; tabela de precedentes qualificados | Não informa a UF nem se o julgado foi superado; decisões monocráticas ficam de fora |

A chave do DataJud é **pública** e divulgada pelo CNJ; pode mudar. Se a API recusar a chave, pegue a vigente na página de acesso do DataJud (`datajud-wiki.cnj.jus.br`) e defina a variável `DATAJUD_API_KEY`. Os termos de uso do DataJud vedam a coleta de dados pessoais: use para conferir precedente, não para levantar informações de pessoas.

## Para pesquisa na web restrita a domínio (caminho B)

Lista para o parâmetro de domínios permitidos da ferramenta de busca:

```
stj.jus.br, stf.jus.br, cnj.jus.br, tst.jus.br, tse.jus.br, stm.jus.br, cjf.jus.br,
trf1.jus.br, trf2.jus.br, trf3.jus.br, trf4.jus.br, trf5.jus.br, trf6.jus.br,
tjes.jus.br, tjsp.jus.br, tjrj.jus.br, tjmg.jus.br, tjrs.jus.br, tjpr.jus.br, tjsc.jus.br, tjba.jus.br,
tjdft.jus.br, tjgo.jus.br, tjpe.jus.br, tjce.jus.br, planalto.gov.br, in.gov.br, lexml.gov.br
```

Para outro estado, acrescente `tj<uf>.jus.br`; Justiça do Trabalho, `trt<n>.jus.br`. O domínio `jus.br` é reservado ao Judiciário.

| Para | Onde |
|---|---|
| STJ — pesquisa de jurisprudência | `scon.stj.jus.br` |
| STJ — processo pelo número de registro | `processo.stj.jus.br/processo/pesquisa/` |
| STJ — temas repetitivos | `processo.stj.jus.br/repetitivos/temas_repetitivos/pesquisa.jsp` |
| STF — jurisprudência e repercussão geral | `jurisprudencia.stf.jus.br` e `portal.stf.jus.br` |
| Enunciados do FONAJE (Juizados) | `cnj.jus.br/enunciados-civeis/` |
| Turma Nacional de Uniformização | `cjf.jus.br` |
| Tribunais de Justiça e Turmas Recursais | consulta de jurisprudência do próprio tribunal |
| Lei federal vigente | `planalto.gov.br` |
| Diário Oficial da União | `in.gov.br` |

Confira sempre se o endereço aberto é mesmo do tribunal (termina em `.jus.br` ou `.gov.br`).

## O que NÃO confirma nada

- Portais privados e agregadores (Jusbrasil, Migalhas, Conjur, vLex, sites de modelos de petição): ajudam a achar o número; a conferência é na fonte oficial.
- Ementa copiada de outra peça, de artigo ou de resposta de IA.
- Memória do modelo: **nunca** é fonte de número, relator, data ou texto de julgado.

## Páginas com CAPTCHA, login ou bloqueio a robôs

Não contornar. Registre "não conferido" e entregue o link para o advogado abrir. Os scripts desta skill não raspam páginas de pesquisa de tribunal: usam apenas a API e os arquivos que os próprios órgãos publicam para uso automatizado.
