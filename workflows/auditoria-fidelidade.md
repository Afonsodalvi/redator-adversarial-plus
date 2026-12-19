# Workflow — Auditoria de Fidelidade aos Autos

> Persona: o assessor do relator, que abre os autos ao lado da peça e confere cada frase que fala dos autos. Uma única afirmação sobre os autos que a página citada desmente faz o julgador desconfiar de toda a peça.

Roda **antes** das simulações do juiz e do adversário, sempre que a peça responde a outra (contestação, réplica, contrarrazões, recurso, memoriais) ou cita documentos dos autos. Sem os autos à mão, pedir ao advogado as peças citadas; se não vierem, listar as afirmações como **não conferidas** — nunca presumir que estão certas.

## 0. Conferência mecânica (quando peça e autos estão em arquivo)

```bash
python3 scripts/conferir_citacoes.py PECA.pdf --autos PASTA_DOS_AUTOS/
```

O script compara letra a letra cada trecho entre aspas com os autos (ignora caixa, acentos, pontuação e quebra de linha) e devolve:

- ✅ **literal** — com arquivo e página: não precisa reconferir o texto, só a **atribuição** (quem disse) e o Id citado.
- ✏️ **quase literal** — as aspas não são fiéis. Mostra o texto da fonte: corrija as aspas ou vire paráfrase.
- ❔ **não localizado** — lei e jurisprudência (conferir na fonte oficial), documento que faltou nos autos fornecidos ou citação que não existe. Cada um precisa de destino.
- **Frases com termos absolutos** — o roteiro do passo 2: cada uma é conferida à mão.

O script não substitui os passos abaixo: ele não sabe se a frase foi atribuída à parte certa, nem se a paráfrase é fiel. Em revisão cega, três revisores (com e sem skill) deixaram passar aspas não literais que o script acha em menos de um segundo.

## 1. Extrair as afirmações sobre os autos

Percorrer a peça inteira e listar, com a página, toda frase que:

1. **Cita entre aspas** a sentença, o recurso, a contestação, um documento ou a lei
2. **Atribui conduta ou conteúdo** a outra peça: "a outra parte afirma / admite / reconhece / repete / não impugna / limita-se a"
3. **Usa absoluto** sobre os autos: *nunca, jamais, nenhum, sempre, todos, apenas, só, expressamente, integralmente, literalmente, confessou, incontroverso*
4. **Aponta Id, página, data, valor, horário ou duração**
5. **Resume decisão ou proposta** da outra parte (ex.: "recusou expressamente a proposta")

## 2. Conferir cada uma na fonte

| Resultado | Critério | Severidade |
|---|---|---|
| ❌ Falsa | Os autos dizem o contrário (ex.: "a ré não impugnou" e impugnou) | 🔴 bloqueante: compromete a credibilidade e pode ser lida como alteração da verdade dos fatos (CPC, art. 80, II) |
| ⚠️ Exagerada | Tem base, mas o absoluto não se sustenta (ex.: "jamais tratou" quando tratou de passagem) | 🟡 relevante |
| ✏️ Aspas não literais | Sentido certo, palavras diferentes | 🟡 se muda o sentido; ⚪ se só a redação |
| 📍 Referência errada | Id, página ou data trocados | ⚪, ou 🟡 se o julgador não acharia o documento |
| ✅ Confere | Texto e referência batem | — |
| ❔ Não conferida | Fonte indisponível | Dúvida para o advogado, nunca 🔴 presumido |

## 3. Corrigir sem enfraquecer

- Trocar o absoluto pela descrição exata ("a peça adversária trata do tema em uma frase, sem enfrentar o fundamento X").
- Aspas só para texto literal; o resto vira paráfrase ("o recurso alega que…").
- Atribuição sempre com fonte: "(Id. ___, pág. ___)".

## Saída
Tabela "Auditoria de fidelidade" no relatório (template), com página da peça → afirmação → o que os autos dizem (com Id/página) → resultado → redação corrigida. **Liste só o que não conferiu** (❌ ⚠️ ✏️ 📍 ❔) e informe o total: "conferidas 52 afirmações; 45 ✅".
