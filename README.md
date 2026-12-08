<div align="center">
  <img src="assets/faro-mark.svg" alt="Marca do Faro: lupa em verde e azul" width="100" />
  <h1>Faro</h1>
  <p><strong>Encontre o que se repete. Decida o que fica.</strong></p>
  <p>Um detetive local para arquivos duplicados e imagens visualmente parecidas.</p>
  <p><img src="https://img.shields.io/badge/Python-3.11%2B-58A8FF?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" /> <img src="https://img.shields.io/badge/versão-1.0.0-70F1CE?style=for-the-badge" alt="Versão 1.0.0" /> <img src="https://img.shields.io/badge/licença-MIT-F9CD77?style=for-the-badge" alt="MIT" /></p>
</div>

<p align="center"><img src="assets/faro-preview.svg" alt="Prévia ilustrada do relatório do Faro" width="100%" /></p>

## O que ele encontra

| Pista | Como funciona |
| --- | --- |
| Duplicatas exatas | Filtra por tamanho e compara SHA-256 do conteúdo. O nome do arquivo não importa. |
| Imagens parecidas | Usa um hash perceptual de 64 bits após corrigir a orientação EXIF. Requer Pillow. |
| Espaço potencial | Soma o tamanho das cópias extras em grupos exatos, preservando uma cópia por grupo. |
| Relatórios | Exporta os grupos e avisos em JSON ou CSV. |

<p align="center"><img src="assets/faro-flow.gif" alt="Animação do fluxo de análise do Faro" width="760" /></p>

## Comece

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[images]'
faro ~/Fotos ~/Downloads --images
```

Somente duplicatas exatas, sem a dependência de imagens:

```bash
pip install -e .
faro ~/Documentos --output relatorio.json
```

Use `--output relatorio.csv` para uma planilha. `--min-size 1024` ignora arquivos menores que 1 KiB; `--exclude '*.tmp'` exclui um padrão. Ajuste `--threshold` entre 0 e 64 para controlar a sensibilidade da comparação visual. O padrão é 5; valores altos aumentam falsos positivos.

## Como ler o resultado

O Faro lê os arquivos e monta grupos. **Nenhum comando remove, move ou altera os arquivos examinados.** O espaço potencial é uma estimativa apenas para duplicatas byte a byte. Imagens parecidas são pistas visuais para revisão humana, não uma indicação de que alguma delas possa ser descartada.

Links simbólicos não são seguidos. Arquivos alterados durante o cálculo do hash são ignorados com um aviso. A comparação de imagens é quadrática no número de imagens, então conjuntos enormes podem demorar.

## Tecnologia

Python 3.11+, Rich para tabelas no terminal, Pillow opcional para imagens, SHA-256 e dHash. O processamento é local; o Faro não envia seus arquivos a serviços externos.

<div align="center"><sub>Faro · um olhar claro para o que ocupa espaço.</sub></div>
<div align="center">
  <img src="assets/faro-mark.svg" alt="Marca do Faro: lupa em verde e azul" width="100" />
  <h1>Faro</h1>
  <p><strong>Encontre o que se repete. Decida o que fica.</strong></p>
  <p>Um detetive local para arquivos duplicados e imagens visualmente parecidas.</p>
  <p><img src="https://img.shields.io/badge/Python-3.11%2B-58A8FF?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" /> <img src="https://img.shields.io/badge/versão-1.0.0-70F1CE?style=for-the-badge" alt="Versão 1.0.0" /> <img src="https://img.shields.io/badge/licença-MIT-F9CD77?style=for-the-badge" alt="MIT" /></p>
</div>

<p align="center"><img src="assets/faro-preview.svg" alt="Prévia ilustrada do relatório do Faro" width="100%" /></p>

## O que ele encontra

| Pista | Como funciona |
| --- | --- |
| Duplicatas exatas | Filtra por tamanho e compara SHA-256 do conteúdo. O nome do arquivo não importa. |
| Imagens parecidas | Usa um hash perceptual de 64 bits após corrigir a orientação EXIF. Requer Pillow. |
| Espaço potencial | Soma o tamanho das cópias extras em grupos exatos, preservando uma cópia por grupo. |
| Relatórios | Exporta os grupos e avisos em JSON ou CSV. |

<p align="center"><img src="assets/faro-flow.gif" alt="Animação do fluxo de análise do Faro" width="760" /></p>

## Comece

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[images]'
faro ~/Fotos ~/Downloads --images
```

Somente duplicatas exatas, sem a dependência de imagens:

```bash
pip install -e .
faro ~/Documentos --output relatorio.json
```

Use `--output relatorio.csv` para uma planilha. `--min-size 1024` ignora arquivos menores que 1 KiB; `--exclude '*.tmp'` exclui um padrão. Ajuste `--threshold` entre 0 e 64 para controlar a sensibilidade da comparação visual. O padrão é 5; valores altos aumentam falsos positivos.

## Como ler o resultado

O Faro lê os arquivos e monta grupos. **Nenhum comando remove, move ou altera os arquivos examinados.** O espaço potencial é uma estimativa apenas para duplicatas byte a byte. Imagens parecidas são pistas visuais para revisão humana, não uma indicação de que alguma delas possa ser descartada.

Links simbólicos não são seguidos. Arquivos alterados durante o cálculo do hash são ignorados com um aviso. A comparação de imagens é quadrática no número de imagens, então conjuntos enormes podem demorar.

## Tecnologia

Python 3.11+, Rich para tabelas no terminal, Pillow opcional para imagens, SHA-256 e dHash. O processamento é local; o Faro não envia seus arquivos a serviços externos.

<div align="center"><sub>Faro · um olhar claro para o que ocupa espaço.</sub></div>
