# Template — Checklist Pré-Protocolo (universal)

**Processo/peça:** {{...}} · **Fatal:** {{...}}

- [ ] Prazo reconferido hoje com `scripts/calcular_prazo.py`: termo inicial tirado do expediente de intimação, dias úteis ou corridos, feriados e suspensões do tribunal informados em `--feriados`; resultado igual ao do sistema do tribunal
- [ ] Peça adequada ao rito (ex.: no JEC, contrarrazões não pedem reforma — ver `lib/juizados-especiais.md`)
- [ ] Endereçamento correto (vara/tribunal/competência)
- [ ] Partes e qualificação corretas (nome do cliente sem erro!)
- [ ] Nº do processo correto em TODAS as páginas
- [ ] Pedidos numerados, certos, determinados; subsidiários explícitos
- [ ] `scripts/conferir_citacoes.py` rodado na versão FINAL da peça: nenhum ✏️; todo ❔ explicado (lei, jurisprudência ou documento identificado)
- [ ] Nenhuma afirmação absoluta sobre peça da outra parte ("nunca", "nenhum", "sequer") sem conferência — auditoria de fidelidade sem ❌ pendente
- [ ] Todo precedente tem ficha ✅ em fonte oficial (`workflows/pesquisa-jurisprudencia.md`), com data da consulta; nenhum tema cancelado ou em revisão; precedente qualificado contrário enfrentado
- [ ] Todo fato citado tem Id/página do documento
- [ ] Documentos anexos: legíveis, nomeados, na ordem citada na peça
- [ ] Preparo/custas: guia correta, valor correto, comprovante anexo (deserção mata recurso!)
- [ ] Procuração/substabelecimento do assinante nos autos
- [ ] Assinatura digital de quem tem poderes
- [ ] Relatório de fragilidades: nenhum 🔴 pendente
- [ ] Cliente informado do protocolo

Protocolado: {{nº do protocolo + data/hora}}.
