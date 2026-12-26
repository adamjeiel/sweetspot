# Decisões

## Aceitas (2026-12-25)

| # | Decisão | Motivo |
|---|---|---|
| 1 | Copiar o arquivo para pasta gerenciada | O original não é tocado e o app não depende da origem |
| 2 | Backup inclui os arquivos de atividade | Eles são a fonte dos dados |
| 3 | Instantes em UTC com offset local | Totais por período corretos |
| 4 | Séries lidas do arquivo, resumos no SQLite | Banco simples; criar cache se ficar lento |
| 5 | FTP, zonas e reprocessamento ficam para a 2.0 | Sem uso no MVP |
| 6 | Rolo/indoor e outros esportes são rejeitados | Fora do escopo atual |
| 7 | Interface em `pt-BR` e `en` desde o início | Evita retrabalho |
| 8 | (2026-12-26) Aceitar GPX além de FIT | As exportações usadas do Strava são GPX |
| 9 | (2026-12-26) Ler GPX com a biblioteca padrão | Sem dependência nova |

## Em avaliação

- `fitdecode` (MIT) como leitor, a validar com FITs reais.
- Camada `platform/` para caminhos, escrita atômica e backups.
- Quem implementa: agente ou modo guia.
- Modalidade quando `sub_sport` é genérico; ciclocross, pista e outros.
- Limiares de GPX: 2 km/h para movimento, 3 m para elevação, aviso de indoor.
