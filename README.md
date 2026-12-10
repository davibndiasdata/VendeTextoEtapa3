# VendeTexto — Etapa 3

Projeto da disciplina de Modelagem de Dados Não Estruturados, do curso de Ciência de Dados para Negócios da UFPB.

**Equipe:** Angélica Maria da Silva, Leonardo Pessoa de Souza e Davi Batista Nóbrega Dias. A Etapa 2 foi elaborada por Angélica e Davi, a partir do código inicial de Angélica, com revisão e apoio técnico do ChatGPT.

O VendeTexto começou com a análise de requisitos em issues públicas do ERPNext. Na Etapa 3, dois pedidos reais inspiraram um protótipo de relatório de vendas. O programa mede a atividade sonora e marca mudanças de imagem na gravação desse protótipo.

## Rodar a demonstração no Windows

Abra o PowerShell na pasta que contém `vendetexto2.py`. Use Python 3.12 de 64 bits. A instalação das bibliotecas exige internet. A análise de mídia roda localmente.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-midia.txt
.\.venv\Scripts\python.exe vendetexto2.py --modo midia
```

O modo usa os arquivos em `dados/midia` e grava em `saida_midia` um JSON, o gráfico de áudio e os quadros do vídeo. Também é possível indicar as entradas separadamente.

```powershell
.\.venv\Scripts\python.exe vendetexto2.py --modo midia --audio "dados\midia\pedido_relatorio.wav" --saida saida_audio
.\.venv\Scripts\python.exe vendetexto2.py --modo midia --video "dados\midia\pedido_relatorio.mp4" --saida saida_video
```

## Resultados e apresentação

- [Análise em JSON](resultados_midia/analise_midia.json)
- [Gráfico do nível do áudio](resultados_midia/audio_nivel.png)
- [Galeria do vídeo](resultados_midia/video_quadros.png)
- [Apresentação atualizada da Etapa 3](apresentacao/etapa3-vendetexto.pdf)

No exemplo, o nível do áudio atingiu o limiar de atividade em **44,2% dos 12 segundos**. A análise marcou duas mudanças visuais, perto de **4 e 8 segundos**, entre 180 quadros. O nível do áudio indica atividade sonora. A leitura do que aparece nos quadros é feita por quem os observa.

## Análise textual e testes

Para instalar as dependências da análise textual e executar a suíte, use o mesmo ambiente:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-torch-cpu.txt
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s testes -v
```

Para rodar a Etapa 2, baixe os modelos uma vez com `--modo preparar` e depois execute `--modo cache --offline`.

```powershell
.\.venv\Scripts\python.exe vendetexto2.py --modo preparar
.\.venv\Scripts\python.exe vendetexto2.py --modo cache --offline
```

Após preparar os modelos, defina `$env:VENDETEXTO_TESTAR_MODELOS="1"` antes de rodar os testes se quiser incluir os quatro casos que usam os modelos reais.
