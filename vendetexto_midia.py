"""Métricas acústicas e visuais para demonstrações de requisitos de software."""

from __future__ import annotations

import json
import math
import wave
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

JANELA_AUDIO_S = 0.1
LIMIAR_AUDIO_DBFS = -35.0
LIMIAR_VIDEO = 20.0
TAMANHO_ANALISE = (160, 90)
MAX_QUADROS_GALERIA = 6


def dbfs(amplitude: float) -> float | None:
    """0 dBFS representa a amplitude máxima de referência; silêncio retorna None."""
    return 20 * math.log10(amplitude) if amplitude > 0 else None


def analisar_audio(caminho: Path) -> tuple[dict, list[tuple[float, float | None]]]:
    """Calcula RMS global e atividade acústica em janelas de 100 ms."""
    janelas = []
    energia_total = 0.0
    quadros_lidos = quadros_ativos = 0
    pico = 0.0
    try:
        with wave.open(str(caminho), "rb") as audio:
            canais = audio.getnchannels()
            taxa = audio.getframerate()
            if audio.getsampwidth() != 2 or audio.getcomptype() != "NONE":
                raise ValueError("use áudio WAV PCM de 16 bits.")
            tamanho_janela = max(1, round(taxa * JANELA_AUDIO_S))
            while dados := audio.readframes(tamanho_janela):
                if len(dados) % (2 * canais):
                    raise ValueError("o arquivo WAV termina com amostras incompletas.")
                amostras = np.frombuffer(dados, dtype="<i2").astype(np.float64) / 32768
                quadros = amostras.size // canais
                energia = float(amostras @ amostras)
                nivel = dbfs(math.sqrt(energia / amostras.size))
                janelas.append((quadros_lidos / taxa, nivel))
                if nivel is not None and nivel >= LIMIAR_AUDIO_DBFS:
                    quadros_ativos += quadros
                quadros_lidos += quadros
                energia_total += energia
                pico = max(pico, float(np.max(np.abs(amostras))))
            if quadros_lidos != audio.getnframes() or not quadros_lidos:
                raise ValueError("o arquivo WAV está vazio ou truncado.")
    except (wave.Error, EOFError) as erro:
        raise ValueError(f"Áudio inválido: {caminho}. Use WAV PCM de 16 bits.") from erro

    return {
        "arquivo": caminho.name,
        "duracao_s": quadros_lidos / taxa,
        "taxa_amostragem_hz": taxa,
        "canais": canais,
        "pico_dbfs": dbfs(pico),
        "rms_dbfs": dbfs(math.sqrt(energia_total / (quadros_lidos * canais))),
        "janela_s": tamanho_janela / taxa,
        "limiar_atividade_dbfs": LIMIAR_AUDIO_DBFS,
        "atividade_s": quadros_ativos / taxa,
        "atividade_pct": 100 * quadros_ativos / quadros_lidos,
    }, janelas


def analisar_video(caminho: Path) -> tuple[dict, list[tuple[float, np.ndarray]]]:
    """Compara quadros consecutivos pela diferença absoluta média em cinza."""
    try:
        import cv2
    except ImportError as erro:
        raise RuntimeError("OpenCV indisponível. Instale requirements-midia.txt.") from erro
    if not caminho.is_file():
        raise FileNotFoundError(f"Vídeo não encontrado: {caminho}")
    captura = cv2.VideoCapture(str(caminho))
    galeria = []
    mudancas = []
    anterior = None
    quantidade = 0
    try:
        if not captura.isOpened():
            raise ValueError(f"Não foi possível abrir o vídeo: {caminho}. Tente MP4 com H.264.")
        fps = captura.get(cv2.CAP_PROP_FPS)
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError(f"O vídeo não informa uma taxa de quadros válida: {caminho}")
        while True:
            leu, quadro = captura.read()
            if not leu:
                break
            instante = quantidade / fps
            miniatura = cv2.resize(quadro, TAMANHO_ANALISE, interpolation=cv2.INTER_AREA)
            cinza = cv2.cvtColor(miniatura, cv2.COLOR_BGR2GRAY)
            guardar_quadro = anterior is None
            if anterior is None:
                altura, largura = quadro.shape[:2]
            else:
                diferenca = float(cv2.absdiff(cinza, anterior).mean())
                if diferenca >= LIMIAR_VIDEO:
                    mudancas.append({"tempo_s": instante, "diferenca_media": diferenca})
                    guardar_quadro = len(galeria) < MAX_QUADROS_GALERIA
            if guardar_quadro:
                altura_quadro, largura_quadro = quadro.shape[:2]
                escala = min(1.0, 640 / max(altura_quadro, largura_quadro))
                dimensoes = (max(1, round(largura_quadro * escala)),
                             max(1, round(altura_quadro * escala)))
                amostra = cv2.resize(quadro, dimensoes, interpolation=cv2.INTER_AREA)
                galeria.append((instante, cv2.cvtColor(amostra, cv2.COLOR_BGR2RGB)))
            anterior = cinza
            quantidade += 1
    finally:
        captura.release()
    if not quantidade:
        raise ValueError(f"Nenhum quadro foi decodificado: {caminho}")
    return {
        "arquivo": caminho.name,
        "duracao_estimada_s": quantidade / fps,
        "fps_nominal": fps,
        "largura_px": largura,
        "altura_px": altura,
        "quadros_decodificados": quantidade,
        "tamanho_analise_px": list(TAMANHO_ANALISE),
        "limiar_mudanca": LIMIAR_VIDEO,
        "mudancas_visuais": mudancas,
    }, galeria


def salvar_grafico_audio(pasta: Path, resumo: dict, janelas: list) -> None:
    figura = Figure(figsize=(9, 3.5), layout="constrained")
    FigureCanvasAgg(figura)
    eixo = figura.subplots()
    tempos = [inicio for inicio, _ in janelas] + [resumo["duracao_s"]]
    piso = -100
    niveis = [max(piso, nivel) if nivel is not None else piso for _, nivel in janelas]
    eixo.stairs(niveis, tempos, color="#176B87", baseline=None, label="RMS por janela")
    eixo.axhline(LIMIAR_AUDIO_DBFS, color="#AD421E", linestyle="--", label="Limiar de atividade")
    eixo.set(xlabel="Tempo (s)", ylabel="Nível RMS (dBFS)", ylim=(piso - 5, 3),
             title="Atividade acústica ao longo do áudio (silêncio no piso do gráfico)")
    eixo.grid(alpha=0.2)
    eixo.legend(loc="lower right")
    figura.savefig(pasta / "audio_nivel.png", dpi=140)


def salvar_galeria_video(pasta: Path, galeria: list) -> None:
    colunas = min(3, len(galeria))
    linhas = math.ceil(len(galeria) / colunas)
    figura = Figure(figsize=(3.6 * colunas, 2.35 * linhas), layout="constrained")
    FigureCanvasAgg(figura)
    figura.suptitle("Primeiro quadro e primeiras mudanças visuais")
    eixos = figura.subplots(linhas, colunas, squeeze=False).flat
    for eixo in eixos:
        eixo.axis("off")
    for eixo, (instante, quadro) in zip(figura.axes, galeria):
        eixo.imshow(quadro)
        eixo.set_title(f"{instante:.2f} s")
    figura.savefig(pasta / "video_quadros.png", dpi=140)


def executar_midia(audio: Path | None, video: Path | None, pasta: Path, demo: bool) -> None:
    resumo = {"origem": "exemplo sintético incluído" if demo else "arquivos informados"}
    if audio is not None:
        resumo["audio"], janelas = analisar_audio(audio)
    if video is not None:
        resumo["video"], galeria = analisar_video(video)

    pasta.mkdir(parents=True, exist_ok=True)
    if audio is not None:
        dados = resumo["audio"]
        salvar_grafico_audio(pasta, dados, janelas)
        print(f"Áudio: {dados['duracao_s']:.2f} s | atividade acústica: {dados['atividade_pct']:.1f}%")
    if video is not None:
        dados = resumo["video"]
        salvar_galeria_video(pasta, galeria)
        print(f"Vídeo: {dados['duracao_estimada_s']:.2f} s | "
              f"{dados['quadros_decodificados']} quadros | "
              f"{len(dados['mudancas_visuais'])} mudanças visuais")
    (pasta / "analise_midia.json").write_text(
        json.dumps(resumo, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"Arquivos gerados em: {pasta}")
