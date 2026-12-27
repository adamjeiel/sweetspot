# AGENTS.md: guia para agentes de IA no Sweetspot

Este é o único guia. Se existirem `CLAUDE.md` ou `GEMINI.md`, eles só apontam para cá.

## Missão

Aplicativo desktop (Windows e Linux) para organizar e analisar atividades de ciclismo. Livre (GPL-3.0), local-first, offline-first, um atleta por instalação.

O escopo está em `docs/SCOPE.md`. Em 2026-12-26 o autor incluiu no MVP as zonas de frequência
cardíaca e o recálculo de atividades já importadas. Zonas de potência, FTP e planejamento de treino
continuam fora.

## Quando um pedido contraria este guia

Antes de agir, confirme duas coisas com o usuário:

1. Se a regra deve mesmo ser quebrada.
2. Se este `AGENTS.md` deve ser alterado para ficar de acordo com o novo pedido.

## Antes de editar

1. Leia `README.md`, `ARCHITECTURE.md`, este arquivo, `docs/SCOPE.md` e `docs/CONTRACTS.md`.
2. Inspecione o código existente.
3. Identifique o módulo responsável e faça mudanças pequenas e cirúrgicas.

Se a tarefa puder afetar dados do usuário, arquitetura, contratos ou escopo, pare e pergunte.

## Fronteiras de arquitetura (`src/sweetspot/`)

| Camada | Responsabilidade |
|---|---|
| `core/` | Modelos, regras de domínio e métricas. Sem Qt, sem SQL, sem leitura de arquivos. |
| `database/` | SQLite, SQL explícito, transações e migrações. |
| `importers/` | Leitura, validação e normalização de GPX e FIT. |
| `platform/` | Caminhos, escrita atômica, backups e diferenças entre sistemas. |
| `services/` | Casos de uso; coordenam as camadas acima. |
| `ui/` | Apresentação. Acessa dados somente por `services/`. |
| `i18n/` | Traduções. |

`integrations/` só será criada quando houver uma integração aprovada. Um teste (`tests/unit/test_architecture.py`) verifica os imports permitidos e que só `ui/` importa Qt.

## Código

- Python 3.11+, com type hints em todas as assinaturas (`mypy src`).
- Ruff (`ruff check`, `ruff format`), linhas de até 100 caracteres.
- `PascalCase` para classes, `snake_case` para funções e módulos, `UPPER_CASE` para constantes.
- Todo `.py` começa com `# SPDX-License-Identifier: GPL-3.0-only`.
- Comentários e docstrings em **inglês simples**. Docstring obrigatória em todo módulo, classe e função com 20 linhas ou mais.
- Comentário explica o porquê, não repete o código.
- Sem `print` (use logging) e sem `except: pass`.

## Como trabalhamos

O rumo é decidido em conjunto. O agente implementa e explica tudo o que escreveu: o que faz, por que e como testar.

## Idiomas

- Conversa com o usuário: português do Brasil.
- Interface: português (`pt-BR`) e inglês (`en`) desde o início. Nenhum texto visível fixo no código: use `tr("chave")`. Um teste falha se faltar chave em algum idioma.

## Dados

- O arquivo importado (GPX ou FIT) é a fonte original e nunca é modificado.
- Antes de mudar a estrutura do banco, o app guarda uma cópia. O recálculo só preenche valores
  derivados e nunca altera o que o usuário editou.
- XML com `DOCTYPE` é rejeitado antes da leitura.
- Escrita atômica para todo arquivo gravado pelo app.
- Uma importação nunca deixa atividade pela metade.
- Testes usam `tmp_path`, nunca a pasta real do usuário.
- Atividades reais (GPX, FIT) podem conter localização de casa: não vão para o repositório sem autorização explícita.

## Proibido sem aprovação

- Adicionar dependências.
- Usar ORM, Qt WebEngine, mapas online ou telemetria.
- Implementar ou deixar esboçado algo fora de `docs/SCOPE.md`.
- Mudar `docs/CONTRACTS.md` em silêncio.

## Testes

- `tests/unit/`: lógica, sem widgets.
- `tests/ui/`: tudo que cria `QApplication` ou widget.
- `tests/integration/`: várias camadas com arquivos reais.

O nome do arquivo descreve o comportamento protegido (`test_import_rejects_running.py`).

## Commits

Em inglês, no imperativo, uma mudança por commit. Nunca reescreva histórico publicado.

## Ao concluir uma tarefa

Rode `ruff check`, `ruff format --check`, `mypy src` e `pytest`. Revise o diff, atualize `CHANGELOG.md` se o usuário perceber a mudança, e responda em português com:

1. Resumo.
2. Arquivos criados ou modificados.
3. Decisões técnicas importantes.
4. Testes e comandos executados.
5. Resultados reais.
6. Problemas e riscos restantes.
7. Próximo passo recomendado.

Nunca diga que um teste passou sem tê-lo executado.
