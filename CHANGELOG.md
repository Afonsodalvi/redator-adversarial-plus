# Changelog

## v2.0.0 — 2026-12-19

Scripts próprios, em Python e só com a biblioteca padrão; a skill deixa de depender de skills que não acompanhavam o repositório original.

- **`scripts/buscar_jurisprudencia.py`** — pesquisa em fontes oficiais com acesso programático: ementas do STJ (Dados Abertos, espelhos de acórdãos), precedentes qualificados do STJ e existência de processos de qualquer tribunal (API Pública do DataJud/CNJ, com validação do dígito verificador). Resultado ordenado por força do precedente e depois por data. Lista fechada de endereços; sem raspagem de páginas protegidas contra robôs
- **`scripts/conferir_citacoes.py`** — compara cada trecho entre aspas da peça com os autos (PDF, DOCX, TXT, MD): literal, quase literal ou não localizado, com arquivo e página; lista as frases com termos absolutos para conferência manual
- **`scripts/calcular_prazo.py`** — termo final em dias úteis ou corridos (CPC, arts. 216, 219, 220 e 224; Lei 9.099, art. 12-A), com a conta dia a dia, feriados nacionais, suspensão de 20/12 a 20/01 e alerta de Carnaval e Corpus Christi
- **`scripts/registrar_evento.py`** — o registro encadeado por SHA-256 que a versão original descrevia sem código; `verificar` aponta a linha alterada
- Novo `workflows/pesquisa-jurisprudencia.md`: dois caminhos (scripts ou pesquisa na web restrita a domínios oficiais), ficha de cada precedente, testes de atualidade
- Novas `lib/fontes-confiaveis.md` e `lib/hierarquia-precedentes.md` (ordem de força do art. 927 do CPC; o que pesa nos Juizados)
- Relatório mais curto: a auditoria lista só o que não conferiu e informa o total; nova rota "revisão rápida"
- Severidade: tese contrária a precedente qualificado sem distinção passa a ser 🔴
- 56 testes automáticos, com dados fictícios e rede simulada; integração contínua no GitHub Actions
- README completo: como a skill funciona, exemplos de saída dos scripts, origem, método e resultado dos testes, tabela do que mudou

Limites conhecidos: chamadas reais às fontes não foram exercitadas no ambiente de desenvolvimento (rode `autoteste`); a v2.0 ainda não passou por novo teste cego.

## v1.1.0 — 2026-12-19

Mudanças motivadas por teste controlado (revisões cegas de contrarrazões reais, com e sem a skill, contra gabarito pré-registrado):

- Novo workflow `auditoria-fidelidade.md`: confere cada citação e cada afirmação sobre os autos e sobre a peça da outra parte; afirmação falsa sobre os autos passa a ser 🔴
- Escala de severidade única no SKILL.md, que prevalece sobre os workflows
- Regra "sem prova, sem fragilidade": cada apontamento traz página da peça e trecho dos autos; o não confirmado vai para "Dúvidas para o advogado"
- Nova `lib/juizados-especiais.md` (recurso inominado e contrarrazões: prazo, termo inicial, preparo, recurso adesivo, art. 46, art. 55)
- Relatório abre com veredito e ordem de execução; seções de auditoria, jurisprudência, dúvidas e "o que está sólido"
- Simulações do juiz e do adversário ampliadas: contradição interna, credibilidade, nexo causal e culpa concorrente, ementa inteira dos precedentes citados, normas que armam o outro lado, inovação recursal

## v1.0.0 — 2026-07-02 (original, @neimaciel)

- Versão inicial: peças com revisão adversarial
- SKILL.md orquestrador (dispatcher + detecção de papel)
- Workflows, templates com placeholders e descrição do registro de evidências
