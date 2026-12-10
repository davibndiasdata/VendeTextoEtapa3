"""Verificações das métricas e da demonstração que acompanha o projeto."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

import numpy as np

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from vendetexto_midia import analisar_audio


class TestMidia(unittest.TestCase):
    def criar_wav(self, caminho, amostras, canais=1):
        with wave.open(str(caminho), "wb") as audio:
            audio.setparams((canais, 2, 1000, 0, "NONE", "not compressed"))
            audio.writeframes(np.asarray(amostras, dtype="<i2").tobytes())

    def test_rms_e_atividade_estereo_com_janela_final_parcial(self):
        # Sinais em oposição entre canais devem conservar a energia.
        amostras = [[16384, -16384]] * 100 + [[0, 0]] * 50
        with tempfile.TemporaryDirectory() as pasta:
            wav = Path(pasta) / "estéreo.wav"
            self.criar_wav(wav, amostras, canais=2)
            resultado, janelas = analisar_audio(wav)

        self.assertAlmostEqual(resultado["duracao_s"], 0.15)
        self.assertAlmostEqual(resultado["atividade_s"], 0.1)
        self.assertAlmostEqual(resultado["atividade_pct"], 100 * 2 / 3)
        self.assertAlmostEqual(resultado["pico_dbfs"], -6.020599913)
        self.assertAlmostEqual(resultado["rms_dbfs"], -7.781512504)
        self.assertEqual(janelas[1], (0.1, None))

    def test_silencio_e_wav_invalido(self):
        with tempfile.TemporaryDirectory() as pasta:
            wav = Path(pasta) / "silencio.wav"
            self.criar_wav(wav, [0] * 200)
            resultado, _ = analisar_audio(wav)
            self.assertIsNone(resultado["rms_dbfs"])
            self.assertIsNone(resultado["pico_dbfs"])
            self.assertEqual(resultado["atividade_pct"], 0)
            wav.write_bytes(b"arquivo invalido")
            with self.assertRaisesRegex(ValueError, "WAV PCM"):
                analisar_audio(wav)

    def test_demo_midia_executa_de_outra_pasta_e_exporta_as_duas_analises(self):
        with tempfile.TemporaryDirectory(prefix="VendeTexto mídia ") as pasta:
            comando = [sys.executable, str(BASE / "vendetexto2.py"),
                       "--modo", "midia", "--saida", "resultado"]
            execucao = subprocess.run(comando, cwd=pasta, capture_output=True,
                                       text=True, encoding="utf-8", timeout=60,
                                       env={**os.environ, "PYTHONUTF8": "1"})
            self.assertEqual(execucao.returncode, 0, execucao.stderr)
            saida = Path(pasta) / "resultado"
            dados = json.loads((saida / "analise_midia.json").read_text(encoding="utf-8"))
            self.assertAlmostEqual(dados["audio"]["duracao_s"], 12.0)
            self.assertGreater(dados["audio"]["atividade_pct"], 0)
            self.assertLess(dados["audio"]["atividade_pct"], 100)
            video = dados["video"]
            self.assertEqual(video["quadros_decodificados"], 180)
            self.assertEqual(len(video["mudancas_visuais"]), 2)
            for mudanca, esperado in zip(video["mudancas_visuais"], (4, 8)):
                self.assertAlmostEqual(mudanca["tempo_s"], esperado, places=1)
            for nome in ("audio_nivel.png", "video_quadros.png"):
                self.assertTrue((saida / nome).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
