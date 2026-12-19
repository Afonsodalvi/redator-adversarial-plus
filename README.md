# redator-adversarial-plus

Skill para o Claude (Claude Code, app do Claude) que redige e **testa peças processuais brasileiras antes do protocolo**: confere cada citação contra os autos, simula o juiz e a parte contrária, busca e confere jurisprudência em **fontes oficiais** e calcula o prazo em dias úteis.

Derivada de [neimaciel/redator-adversarial](https://github.com/neimaciel/redator-adversarial) (MIT). A versão original traz as personas de juiz e adversário; esta acrescenta a auditoria contra os autos, as regras de Juizados Especiais e quatro scripts próprios, sem depender de outras skills.

> Ferramenta de apoio. Não substitui a leitura dos autos nem a conferência do advogado, que responde pela peça. Todo precedente deve ser aberto no site do tribunal antes de ser citado.

## O que tem aqui

| Pasta | Conteúdo |
|---|---|
| `SKILL.md` | Instruções da skill: rotas, escala de severidade, princípios, formato da entrega |
| `workflows/` | Redação estruturada · auditoria de fidelidade aos autos · simulação do juiz · simulação do adversário · pesquisa de jurisprudência |
| `lib/` | Fontes confiáveis · força dos precedentes (CPC, art. 927) · conferência de precedentes · Juizados Especiais · fragilidades recorrentes |
| `templates/` | Relatório de fragilidades · checklist pré-protocolo |
| `scripts/` | Quatro scripts em Python, **só com a biblioteca padrão** (nada para instalar) |
| `tests/` | 56 testes automáticos, com dados fictícios e sem rede |

## Os scripts

```bash
# Aspas da peça × autos: acha citação que não é literal e a que não existe
python3 scripts/conferir_citacoes.py peca.pdf --autos pasta_dos_autos/

# Jurisprudência em fontes oficiais
python3 scripts/buscar_jurisprudencia.py autoteste                     # esta máquina alcança as fontes?
python3 scripts/buscar_jurisprudencia.py temas "transporte aéreo"      # há tese de repetitivo?
python3 scripts/buscar_jurisprudencia.py stj "negativa de embarque" "dever de informação" --meses 12
python3 scripts/buscar_jurisprudencia.py processo 0000000-00.0000.0.00.0000   # o julgado citado existe?

# Prazo em dias úteis, com a conta dia a dia
python3 scripts/calcular_prazo.py --ciencia 2026-11-17 --dias 10 --feriados 2026-12-07

# Registro de eventos encadeado por hash (opcional)
python3 scripts/registrar_evento.py verificar
```

Requisitos: Python 3.9 ou mais novo. Para ler PDF, o `pdftotext` (`brew install poppler` no macOS; `apt install poppler-utils` no Linux).

### De onde vem a jurisprudência

| Fonte | Uso | O que **não** faz |
|---|---|---|
| [Dados Abertos do STJ](https://dadosabertos.web.stj.jus.br) — espelhos de acórdãos e precedentes qualificados (licença CC-BY) | Pesquisa por termos nas ementas; resultado ordenado por **força** (tema repetitivo → Corte Especial → Seção → Turma) e depois por **data** | Não traz decisões monocráticas nem diz se o julgado foi superado |
| [API Pública do DataJud](https://www.cnj.jus.br/sistemas/datajud/api-publica/) (CNJ) | Confere se um processo de qualquer tribunal existe: classe, órgão julgador, movimentos; valida o dígito verificador | Não traz ementa nem inteiro teor |
| Pesquisa na web restrita a domínios oficiais (`lib/fontes-confiaveis.md`) | STF, TJs, Turmas Recursais, súmulas, FONAJE — e tudo, quando a máquina não alcança as duas fontes acima | Depende da ferramenta de busca do Claude |

O script fala **somente** com `api-publica.datajud.cnj.jus.br` e `dadosabertos.web.stj.jus.br` (a lista está no código e é testada). Ele **não raspa** as páginas de pesquisa dos tribunais (SCON, portal do STF, sites dos TJs): elas têm proteção contra robôs, e contornar isso não é uma opção. Os arquivos mensais do STJ ficam em cache em `~/.cache/redator-adversarial-plus` (alguns MB por órgão e mês).

A chave usada no DataJud é a **chave pública** divulgada pelo CNJ. Se ela mudar, defina `DATAJUD_API_KEY` com a vigente.

## Instalação

**Claude Code** — copie a pasta para as skills do usuário ou do projeto:

```bash
git clone <url-deste-repositorio> ~/.claude/skills/redator-adversarial-plus
```

**App do Claude** — gere o pacote `.skill` e adicione-o às suas skills (se a sua organização permitir):

```bash
bash empacotar.sh        # cria dist/redator-adversarial-plus.skill
```

Depois, peça: "revisão completa desta peça antes de protocolar", "confere se as citações batem com os autos", "busca precedente recente do STJ sobre …", "até quando posso protocolar?".

## Testes

```bash
python3 -m unittest discover -s tests -t .
```

Os testes não acessam a internet: a rede é simulada com arquivos de `tests/fixtures`, que reproduzem o formato das fontes oficiais com **dados fictícios**.

### O que foi e o que não foi testado

- **Testado:** lógica dos quatro scripts (56 testes); conferência de citações em duas peças reais de 16 páginas, fora deste repositório.
- **Não testado ao vivo:** as chamadas reais ao DataJud e ao portal do STJ. O ambiente em que a v2.0 foi escrita não tinha acesso a esses endereços. Os formatos foram tirados da documentação e de arquivos oficiais lidos em 19/12/2026. **Rode `buscar_jurisprudencia.py autoteste` na sua máquina** antes de confiar; se algo falhar, abra uma issue com a mensagem.
- **Avaliação da skill:** as versões 1.0 e 1.1 passaram por revisão cega de contrarrazões reais contra um gabarito de 17 defeitos conhecidos (26 pontos): sem skill, 83%; skill original, 81% e nenhum 🔴; v1.1, 96% e três 🔴. Foi um único caso (n = 1). A v2.0 ainda não repetiu esse teste; o que ela acrescenta de mensurável é o conferidor de citações, que acha em menos de um segundo a citação não literal que todos os revisores deixaram passar.

## Cuidados com dados

- **Nunca** suba autos, peças de clientes ou `evidence/log.jsonl` para o repositório (o `.gitignore` já barra as pastas usuais).
- `tests/fixtures` só aceita dados fictícios.
- O DataJud é para conferir precedente citado; os termos de uso vedam coleta de dados pessoais.

## Licença

MIT. Obra original © 2026 Nei Maciel; alterações © 2026 dos autores desta versão. Veja `LICENSE`.
