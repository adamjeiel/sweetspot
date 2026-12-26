# Decisões

## Aceitas (2026-12-25)

| # | Decisão | Motivo |
|---|---|---|
| 1 | Copiar o FIT para pasta gerenciada | O original não é tocado e o app não depende da origem |
| 2 | Backup inclui os FITs | Eles são a fonte dos dados |
| 3 | Instantes em UTC com offset local | Totais por período corretos |
| 4 | Séries lidas do FIT, resumos no SQLite | Banco simples; criar cache se ficar lento |
| 5 | FTP, zonas e reprocessamento ficam para a 2.0 | Sem uso no MVP |
| 6 | Rolo/indoor e outros esportes são rejeitados | Fora do escopo atual |
| 7 | Interface em `pt-BR` e `en` desde o início | Evita retrabalho |

## Em avaliação

- `fitdecode` (MIT) como leitor, a validar com FITs reais.
- Camada `platform/` para caminhos, escrita atômica e backups.
- Quem implementa: agente ou modo guia.
- Modalidade quando `sub_sport` é genérico; ciclocross, pista e outros.
- Tempo em movimento no dashboard e elevação do aparelho.
