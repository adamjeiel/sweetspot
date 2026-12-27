# Escopo do MVP

## Entra

- Desktop Windows e Linux (PySide6, Qt Widgets), em `pt-BR` e `en`.
- Configuração inicial e um perfil de atleta (nome e foto opcionais).
- Importação manual de `.GPX` e `.FIT`, individual e em lote, com cópia para a pasta gerenciada.
- Ciclismo ao ar livre: estrada, gravel e XC.
- Duplicidade confirmada (hash) e possível (semelhança).
- Biblioteca com filtros por data e modalidade e pesquisa.
- Editar título, notas e modalidade; excluir atividade.
- Detalhes com métricas disponíveis, gráficos e traçado. Mapa simplificado nas cores do app
  sob o traçado (dados do OpenStreetMap, via OpenFreeMap),
  opcional e desligado por padrão, baixado apenas para o pedal aberto e guardado em cache.
- Dashboard que alterna entre semana, mês e ano, com tendência, comparação com o período anterior
  e barras de volume. Em cada período: distância, tempo em
  movimento, subida total, tempo em subida, potência média, zona de FC principal, quantidade e
  modalidades.
- Mapa de calor das rotas na barra lateral, offline e sem mapa de fundo.
- Consistência diária na barra lateral: 14 semanas, um quadrado por dia, pelo tempo em movimento.
- Pedais favoritos, marcados em Detalhes e listados na barra lateral.
- Cinco zonas de frequência cardíaca, com máxima estimada pelos pedais ou informada pelo atleta.
- Recalcular, a partir do arquivo original, os valores novos de atividades já importadas.
- Backups manuais e automáticos (banco, configurações e arquivos de atividade) com restauração validada.

## Não entra

- Rolo/indoor, atividades virtuais e outros esportes (rejeitados quando identificáveis).
- FTP, zonas de potência e métricas avançadas.
- Edição de GPX ou FIT, calendário avançado, personalização profunda.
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
