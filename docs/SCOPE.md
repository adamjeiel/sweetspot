# Escopo do MVP

## Entra

- Quatro temas (padrão, e-ink, Gruvbox e Catppuccin), cada um claro e escuro, escolhidos em
  Configurações. O modo avançado só usa as duas cores do tema.
- Desktop Windows e Linux (PySide6, Qt Widgets), em `pt-BR`, `en` e `es`.
- Fotos em cada pedal (até 12): o app guarda uma cópia reduzida e sem metadados, incluída nos
  backups.
- Caderno de treino: sensação (1 a 5), esforço (1 a 10) e texto em cada pedal, com uma tela que
  lista os registros. Só dentro do pedal, sem entradas soltas.
- Primeira tela com nome, foto, peso, FTP, FC máxima, tema e modo escuro, todos opcionais, além de
  idioma e pasta.
- IA opcional com a chave do próprio usuário (Google Gemini), em formato de chat: sobre todos os
  pedais (com período) ou um só, escolhendo os campos enviados. Desligada até salvar uma chave.
- Abas no topo: Dashboard, Biblioteca, Bikes, Treinos e Perfil. Na barra lateral: Caderno, IA e
  Config & Backup. O pedal abre dentro da Biblioteca, com botão de voltar.
- Configuração inicial e um perfil de atleta: nome, foto, peso, altura, FTP, FC máxima, limites das
  zonas e métricas mostradas no Dashboard, todos opcionais.
- Relação peso-potência (W/kg) no Perfil, a partir do FTP e do peso salvos.
- Zonas de potência calculadas a partir do FTP, com o tempo em cada uma nos Detalhes.
- Potência nos Detalhes: a do medidor, ou uma estimativa identificada como tal, que pode ser
  desligada no perfil.
- Modo avançado, ligado no Dashboard e lembrado: mais presença das cores do tema no app; nos Detalhes, potência normalizada, IF e TSS do pedal; e tela de análise com carga por semana (TSS), melhores potências, potência
  normalizada e IF das últimas 6 semanas.
- Treinos prontos e personalizáveis, com alvos em % do FTP, exportados em `.zwo`.
- Contratos das integrações futuras (ciclocomputador, FIT, Strava, Garmin), só no papel.
- Bikes com especificações (quadro, guidão, pneu, peso), uma bike padrão e a bike de cada pedal.
- Manutenção por distância ou dias, numa lista com o que falta e o que venceu.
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
- Forma e fadiga (CTL/ATL) e outras métricas além das do modo avançado e do W/kg; vento e vácuo na
  estimativa de potência.
- Edição de GPX ou FIT, calendário avançado, personalização profunda (além dos quatro temas).
- Outras integrações com rede ou login (Strava, Garmin), envio direto a ciclocomputador e planos de
  treino com calendário.
- Enviar trajeto GPS ou fotos à IA, e guardar o histórico das conversas.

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
