# Escopo do MVP

## Entra

- Desktop Windows e Linux (PySide6, Qt Widgets), em `pt-BR` e `en`.
- Configuração inicial e um perfil de atleta.
- Importação manual de `.GPX` e `.FIT`, individual e em lote, com cópia para a pasta gerenciada.
- Ciclismo ao ar livre: estrada, gravel e XC.
- Duplicidade confirmada (hash) e possível (semelhança).
- Biblioteca com filtros por data e modalidade e pesquisa.
- Editar título, notas e modalidade; excluir atividade.
- Detalhes com métricas disponíveis, gráficos e traçado sem mapas online.
- Dashboard: distância semanal, mensal e anual, tempo, elevação, quantidade e modalidades.
- Backups manuais e automáticos (banco, configurações e arquivos de atividade) com restauração validada.

## Não entra

- Rolo/indoor, atividades virtuais e outros esportes (rejeitados quando identificáveis).
- FTP, zonas, métricas avançadas e reprocessamento.
- Edição de GPX ou FIT, heatmaps, calendário avançado, personalização profunda.
- Integrações externas (incluindo Strava) e planejamento de treino.

## Critérios de conclusão

- [ ] Instala e inicia no Windows e no Linux.
- [ ] O primeiro uso explica onde os dados ficam e o funcionamento offline.
- [ ] Importa GPX e FIT válidos e explica a rejeição dos inválidos.
- [ ] Arquivo sem algum sensor é importado sem inventar dados.
- [ ] Duplicatas são tratadas de forma segura.
- [ ] A biblioteca permite localizar e abrir atividades.
- [ ] Detalhes, gráficos e dashboard funcionam.
- [ ] Backup e restauração são validados.
- [ ] Falhas não deixam atividade parcial nem destroem dados.
- [ ] Testes, documentação e `AGENTS.md` atualizados.
