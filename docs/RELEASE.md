# Como publicar uma versão

O workflow `.github/workflows/build.yml` testa no Linux e no Windows e monta o `.deb` e o `.exe` a
cada push na `main`. Uma tag `v*` também publica o release no GitHub, marcado como pré-lançamento.

## Passos

1. Atualize `version` em `pyproject.toml`, rode `uv lock` e atualize o `CHANGELOG.md`.
2. Envie para a `main` e espere o workflow ficar verde:

   ```bash
   git push
   gh run watch
   ```

3. Crie a tag, com o mesmo número da versão, e envie:

   ```bash
   git tag -a v0.1.0 -m "Sweetspot 0.1.0"
   git push origin v0.1.0
   gh run watch
   ```

4. Confira os arquivos publicados:

   ```bash
   gh release view v0.1.0
   ```

Nunca mova uma tag já publicada. Se algo sair errado, publique a versão seguinte.

## Montar no próprio computador (Linux)

```bash
uv sync --group build
uv run --group build pyinstaller --noconfirm --windowed --name sweetspot \
  --paths src --collect-data sweetspot packaging/entry.py
bash packaging/build_deb.sh "$(uv version --short)"
```
