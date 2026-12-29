# Decisões

## Aceitas (2026-12-25)

| # | Decisão | Motivo |
|---|---|---|
| 1 | Copiar o arquivo para pasta gerenciada | O original não é tocado e o app não depende da origem |
| 2 | Backup inclui os arquivos de atividade | Eles são a fonte dos dados |
| 3 | Instantes em UTC com offset local | Totais por período corretos |
| 4 | Séries lidas do arquivo, resumos no SQLite | Banco simples; criar cache se ficar lento |
| 5 | FTP, zonas e reprocessamento ficam para a 2.0 (revista pela 19) | Sem uso no MVP |
| 6 | Rolo/indoor e outros esportes são rejeitados | Fora do escopo atual |
| 7 | Interface em `pt-BR` e `en` desde o início | Evita retrabalho |
| 8 | (2026-12-26) Aceitar GPX além de FIT | As exportações usadas do Strava são GPX |
| 9 | (2026-12-26) Ler GPX com a biblioteca padrão | Sem dependência nova |
| 10 | (2026-12-26) Distância em movimento, elevação com limiar de 1 m | Mais próximo do Strava no pedal de referência |
| 11 | (2026-12-26) Camada `platform/` mantida; leitor de GPX próprio em `importers/` | Separação de responsabilidades |
| 12 | (2026-12-26) Rumo decidido em conjunto; o agente implementa e explica | O autor quer aprender |
| 13 | (2026-12-26) Excluir manda o arquivo para a lixeira do sistema, via Qt | Recuperável, sem dependência nova |
| 14 | (2026-12-26) A semana começa no domingo | Preferência do autor |
| 15 | (2026-12-26) Backup automático diário ao abrir, mantendo 7 | Simples e limitado |
| 16 | (2026-12-26) Trocar de pasta copia, confere e mantém a antiga | Não arriscar arquivos |
| 17 | (2026-12-26) Lixeira do Qt confirmada no computador do autor | Teste manual |
| 18 | (2026-12-26) Dashboard parte do mockup do autor, sem a coluna lateral nem a meta anual | Ficam como referência para depois |

| 19 | (2026-12-26) Zonas de FC e recálculo entram no MVP; potência fica sem zonas | Análises mais úteis; base para treino no futuro |
| 20 | (2026-12-26) Semana e mês no dashboard, ano em tela separada | Preferência do autor |
| 21 | (2026-12-27) `.exe` portátil e `.deb`, montados com PyInstaller no GitHub Actions | Sem ferramenta extra de instalador |
| 22 | (2026-12-27) `.FIT` e Strava ficam para o fim; 0.1.0 sai só com GPX | Preferência do autor |
| 23 | (2026-12-27) Mapa do OpenStreetMap sob demanda, opcional | Ver o terreno sem deixar de funcionar offline |
| 24 | (2026-12-27) Mapa de calor offline, sem mapa de fundo | Não pedir ao servidor a área de todos os pedais |
| 25 | (2026-12-27) Mapa vetorial do OpenFreeMap no lugar das imagens do OpenStreetMap | Mapa simples, nítido e nas cores do app, sem dependência nova |
| 26 | (2026-12-27) Nova interface pelo mockup: favoritos e Dashboard com semana, mês e ano | Uma tela só para os três períodos |
| 27 | (2026-12-27) Interface também em espanhol | Pedido do autor |
| 28 | (2026-12-27) FTP, zonas de potência e tela de perfil entram no escopo, guardados em `settings.json` | Base para equipamentos e potência, sem migrar o banco |
| 29 | (2026-12-28) Bikes e manutenção no banco (migração 0004); vencimentos em lista, sem calendário em grade | Base para a potência e mais simples de ler |
| 30 | (2026-12-28) Potência estimada calculada ao abrir o pedal, sem gravar; o Dashboard continua só com a medida | Mudar peso ou bike vale na hora, sem recalcular o banco |
| 31 | (2026-12-28) Modo avançado numa tela fora das abas, calculado ao abrir, só das últimas 6 semanas | Atalho na home, sem migrar o banco e sem ler a biblioteca inteira |
| 32 | (2026-12-28) Treinos no banco (migração 0005) e exportação `.zwo`; integrações só como contrato | Funciona offline e sem dependência nova |
| 33 | (2026-12-28) Modo avançado virou liga/desliga salvo, com visual colorido; a análise continua fora das abas. Importar saiu das abas e virou o botão "+" do Dashboard | Pedido do autor |
| 34 | (2026-12-28) Cores numa paleta por tema, lidas ao desenhar; trocar de tema recria as telas. Modo avançado usa só as duas cores do tema | Pedido do autor |
| 35 | (2026-12-29) Fotos como cópia JPEG reduzida e sem metadados, na pasta de atividades (migração 0006) | Backup leve e sem localização escondida na foto |
| 36 | (2026-12-29) Caderno só dentro do pedal: sensação, esforço e as notas que já existiam; tela própria só lista | Não duplica o campo de notas |
| 37 | (2026-12-29) Chat com Gemini e chave do usuário, só com a biblioteca padrão; chave em arquivo próprio e histórico só na memória | Sem dependência nova; chave fora dos backups |

## Em avaliação

- `fitdecode` (MIT) como leitor, a validar com FITs reais.
- Regra de velocidade máxima, a calibrar com mais pedais.
- Modelos locais (Ollama) no chat de IA.
