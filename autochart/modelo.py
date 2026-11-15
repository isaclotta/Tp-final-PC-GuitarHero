"""Módulo interno de autochart: la red. Para usarla, ver autochart/__init__.py (función generar).

Generador de charts de guitarra de 5 trastes a partir de un audio, en PyTorch: port del motor de Autochart
(https://github.com/dvar0/autochart, AGPL-3.0) con sus modelos Fretformer v1 (pesos CC BY-NC-SA 4.0).

Etapas (las mismas que engine/lib/onnx/*.cjs de Autochart):
    audio -> Demucs (separa batería, bajo, voz y resto) -> Beat This (grilla de beats)
          -> mel por beat (5 canales) -> codificador -> decodificador autoregresivo -> notas

Los modelos (carpeta autochart/modelos):
- htdemucs.pt: Demucs htdemucs oficial (paquete demucs, MIT), el mismo que usa Autochart.
- beat_this.pt: Beat This (paquete beat_this, MIT) con los pesos reentrenados de Autochart.
- transcriptor.pt: el transcriptor Fretformer, cuya arquitectura está definida acá (reconstruida de los grafos ONNX
  que publica Autochart; los pesos se convirtieron de esos grafos).
- mel.pt: kernels de la STFT y bancos mel de los dos espectrogramas; prefix_tables.npz: sesgos de los "knobs".

Respecto del motor original, para que tarde menos: el caché de atención queda en la GPU, las dificultades se
generan juntas en un mismo lote, el guidance se calcula solo si hay algún knob fijo (si no, no cambia nada) y la
separación y la grilla se calculan una vez por canción.
"""

import math
import os
import subprocess
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from .tipos import Nota

# ----------------------------------------------------------------------
# Vocabulario (chartEventStream.cjs)
# ----------------------------------------------------------------------
TICKS_PER_BEAT = 48
SUSTAIN_BUCKET_TICKS = [12, 24, 36, 48, 72, 96, 144, 192, 288, 384, 576, 768]
DIFICULTADES = ["expert", "hard", "medium", "easy"]
PAD, BOS, EOS, BEAT = 0, 1, 2, 3
DIFF_BASE = 4
POS_BASE = 8
NOTE_BASE = 56
OPEN_TOKEN = 87
MOD_HOPO, MOD_TAP = 88, 89
SUS_BASE = 90
INTENSITY_BASE = 102
DESC_BASE = 110
N_DESCRIPTORS, DESC_BINS = 5, 8
DESC_AUTO = 7
VOCAB = 150

# Demucs (manifest.stages.demucs)
DEMUCS_FUENTES = ["drums", "bass", "other", "vocals"]
DEMUCS_SEGMENTO = 343980
DEMUCS_SOLAPAMIENTO = 0.25
DEMUCS_HOP = 1024

# Beat This (manifest.stages.beat)
BEAT_FPS = 50
BEAT_CHUNK = 1500
BEAT_BORDE = 6

# Transcriptor (manifest.stages.transcriber)
FRAME_DURACION = 512 / 22050
FRAMES_POR_BEAT = 32
MAX_BEATS = 1280
MAX_TOKENS = 8192
N_CAPAS, N_CABEZAS, DIM_CABEZA = 10, 8, 64


# ----------------------------------------------------------------------
# Audio (audioDecode.cjs: siempre con ffmpeg, como el motor original)
# ----------------------------------------------------------------------

def _ffmpeg(args, entrada=None):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", *args], input=entrada,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg falló: {r.stderr.decode(errors='replace')[-500:]}")
    return r.stdout


def decodificar(ruta, sr, canales):
    """(frames, canales) float32."""
    datos = _ffmpeg(["-i", ruta, "-vn", "-ar", str(sr), "-ac", str(canales), "-f", "f32le", "-"])
    return np.frombuffer(datos, dtype=np.float32).reshape(-1, canales)


def remuestrear_estereo(x, sr_desde, sr_hasta):
    """x: (frames, 2) float32 -> (frames', 2), con el mismo remuestreador de ffmpeg."""
    datos = _ffmpeg(["-f", "f32le", "-ar", str(sr_desde), "-ac", "2", "-i", "-", "-ar", str(sr_hasta), "-ac", "2",
                     "-f", "f32le", "-"], entrada=np.ascontiguousarray(x, dtype=np.float32).tobytes())
    return np.frombuffer(datos, dtype=np.float32).reshape(-1, 2)


# ----------------------------------------------------------------------
# Generador de números aleatorios del motor original (mulberry32), para obtener los mismos charts
# ----------------------------------------------------------------------

class Mulberry32:
    def __init__(self, semilla):
        self.a = (int(semilla) & 0xFFFFFFFF) or 0x9E3779B9

    def siguiente(self):
        m = 0xFFFFFFFF
        self.a = (self.a + 0x6D2B79F5) & m
        a = self.a
        t = ((a ^ (a >> 15)) * (1 | a)) & m
        t = ((t + (((t ^ (t >> 7)) * (61 | t)) & m)) & m) ^ t
        return ((t ^ (t >> 14)) & m) / 4294967296


def _muestrear(logits, temperatura, top_p, rng, n_beats, beats_emitidos):
    """sampleNext de transcribe.cjs (mismas operaciones en float32 y mismo orden de desempate)."""
    lg = logits.astype(np.float32).copy()
    lg[PAD] = -np.inf
    lg[BOS] = -np.inf
    if beats_emitidos >= n_beats:
        lg[BEAT] = -np.inf
    else:
        lg[EOS] = -np.inf
    if temperatura <= 0:
        return int(np.argmax(lg))
    escalados = (lg / np.float32(max(temperatura, 1e-8))).astype(np.float32)
    maximo = escalados.max()
    probs = np.where(np.isinf(escalados), 0, np.exp(escalados - maximo)).astype(np.float32)
    suma = float(probs.astype(np.float64).sum())
    if suma <= 0:
        return int(np.argmax(lg))
    probs = (probs / suma).astype(np.float32)
    orden = sorted(range(VOCAB), key=lambda i: (-probs[i], i))
    if 0 < top_p < 1:
        acumulado, elegidos = 0.0, []
        for k, i in enumerate(orden):
            if k == 0 or acumulado < top_p:
                elegidos.append(i)
            acumulado += float(probs[i])
        suma_elegidos = float(sum(float(probs[i]) for i in elegidos))
        p = [np.float32(float(probs[i]) / suma_elegidos) for i in elegidos]
    else:
        elegidos, p = list(range(VOCAB)), list(probs)
    r = rng.siguiente()
    acumulado = 0.0
    for i, pi in zip(elegidos, p):
        acumulado += float(pi)
        if r < acumulado:
            return i
    return elegidos[-1]


# ----------------------------------------------------------------------
# Tokens -> notas (decodeTokens de chartEventStream.cjs)
# ----------------------------------------------------------------------

def decodificar_tokens(tokens):
    """Lista de eventos (beat, tick, bitmap, open, hopo, tap, sustain_ticks)."""
    eventos, beat = [], -1
    pos, hopo, tap = None, False, False
    for token in tokens:
        if token == PAD or token == BOS or DIFF_BASE <= token < POS_BASE or INTENSITY_BASE <= token < VOCAB:
            continue
        if token == EOS:
            break
        if token == BEAT:
            pos, hopo, tap = None, False, False
            beat += 1
        elif POS_BASE <= token < NOTE_BASE:
            pos = token - POS_BASE
        elif token == MOD_HOPO:
            hopo = True
        elif token == MOD_TAP:
            tap = True
        elif NOTE_BASE <= token <= OPEN_TOKEN:
            if pos is None:
                continue
            es_open = token == OPEN_TOKEN
            eventos.append([max(beat, 0), pos, 0 if es_open else token - NOTE_BASE + 1, es_open, hopo, tap, 0])
            pos, hopo, tap = None, False, False
        elif SUS_BASE <= token < INTENSITY_BASE:
            if eventos and not eventos[-1][6]:
                eventos[-1][6] = SUSTAIN_BUCKET_TICKS[token - SUS_BASE]
    return eventos


def _grilla_a_segundos(beats, g):
    """Posición en la grilla (en ticks de 1/48 de beat) -> segundos, interpolando entre beats."""
    b, frac = divmod(g, TICKS_PER_BEAT)
    b = int(b)
    if b + 1 < len(beats):
        return beats[b] + frac / TICKS_PER_BEAT * (beats[b + 1] - beats[b])
    ultimo = beats[-1] - beats[-2]
    return beats[-1] + (g / TICKS_PER_BEAT - (len(beats) - 1)) * ultimo


def eventos_a_notas(eventos, beats):
    notas = []
    # hopo y tap son técnicas de Guitar Hero que el juego no usa: no se entregan
    for beat, tick, bitmap, es_open, _hopo, _tap, sus in sorted(eventos, key=lambda e: e[0] * 48 + e[1]):
        g = beat * TICKS_PER_BEAT + tick
        inicio = _grilla_a_segundos(beats, g)
        duracion = _grilla_a_segundos(beats, g + sus) - inicio if sus else 0.0
        # una nota "al aire" (open: se toca sin apretar ningún botón) se entrega como una nota en el carril 0
        trastes = (0,) if es_open else tuple(f for f in range(5) if bitmap & (1 << f))
        # float(): números comunes de Python (no de numpy), que se imprimen y redondean como cualquier float
        notas.append(Nota(round(float(inicio), 4), trastes, round(float(duracion), 4)))
    return notas


# ----------------------------------------------------------------------
# Grilla de beats (beatDetect.cjs)
# ----------------------------------------------------------------------

def _mediana_local(valores, i, ventana=9):
    mitad = ventana >> 1
    return float(np.median(valores[max(0, i - mitad):min(len(valores), i + mitad + 1)]))


def _picos(logits):
    n = len(logits)
    picos = []
    for i in range(n):
        if logits[i] > 0 and logits[i] == logits[max(0, i - 3):min(n, i + 4)].max():
            picos.append(i)
    return picos


def _deduplicar(picos, ancho=1):
    if not picos:
        return []
    resultado, p, c = [], float(picos[0]), 1
    for p2 in picos[1:]:
        if p2 - p <= ancho:
            c += 1
            p += (p2 - p) / c
        else:
            resultado.append(p)
            p, c = float(p2), 1
    resultado.append(p)
    return resultado


def _quitar_espurios(t, min_ratio=0.6):
    t = np.array(t, dtype=np.float64)
    cambio = True
    while cambio and len(t) > 4:
        cambio = False
        d = np.diff(t)
        mediana = float(np.median(d))
        for i in range(len(d)):
            if d[i] < min_ratio * _mediana_local(d, i) and d[i] < min_ratio * mediana:
                t = np.delete(t, i + 1)
                cambio = True
                break
    return t


def _rellenar_faltantes(t, max_ratio=1.7):
    if len(t) < 2:
        return np.array(t, dtype=np.float64)
    d = np.diff(t)
    salida = [t[0]]
    for i in range(len(d)):
        mediana = _mediana_local(d, i)
        if d[i] > max_ratio * mediana and mediana > 0:
            n = round(d[i] / mediana) - 1
            for k in range(1, n + 1):
                salida.append(t[i] + d[i] * k / (n + 1))
        salida.append(t[i + 1])
    return np.array(salida)


def _suavizar(t, ganancia=0.15, ventana=9):
    if len(t) < 2:
        return np.array(t, dtype=np.float64)
    d = np.diff(t)
    salida = [t[0]]
    for i in range(len(d)):
        objetivo = _mediana_local(d, i, ventana)
        deriva = t[i + 1] - (salida[-1] + objetivo)
        salida.append(salida[-1] + max(objetivo + ganancia * deriva, 0.05))
    return np.array(salida)


def _agregar_entrada(t):
    if len(t) < 2:
        return t, 0
    entrada, d0 = t[0], t[1] - t[0]
    if entrada <= 0.1 * d0 or d0 <= 0:
        return t, 0
    n = max(1, round(entrada / d0))
    return np.concatenate([np.arange(n) * entrada / n, t]), n


# ----------------------------------------------------------------------
# Transcriptor (arquitectura de Fretformer v1)
# ----------------------------------------------------------------------

D_MODEL, N_CABEZAS_T, D_FF = 512, 8, 2048


class _Frontend(nn.Module):
    """Cada beat (5 canales x 80 mels x 32 frames) -> vector de 512."""

    def __init__(self):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(5, 32, 3, 2, 1), nn.GroupNorm(4, 32), nn.GELU(),
            nn.Conv2d(32, 64, 3, 2, 1), nn.GroupNorm(8, 64), nn.GELU(),
            nn.Conv2d(64, 128, 3, 2, 1), nn.GroupNorm(8, 128), nn.GELU(),
        )
        self.proj = nn.Sequential(nn.Flatten(), nn.Linear(128 * 10 * 4, D_MODEL), nn.GELU(), nn.Dropout(0.0),
                                  nn.LayerNorm(D_MODEL))

    def forward(self, beat_mel):
        b, n = beat_mel.shape[:2]
        return self.proj(self.conv(beat_mel.reshape(b * n, 5, 80, 32))).reshape(b, n, D_MODEL)


class _CapaDecodificador(nn.Module):
    """Como nn.TransformerDecoderLayer(norm_first=True, activation=relu), con los mismos nombres de parámetros."""

    def __init__(self):
        super().__init__()
        self.self_attn = nn.MultiheadAttention(D_MODEL, N_CABEZAS_T, batch_first=True)
        self.multihead_attn = nn.MultiheadAttention(D_MODEL, N_CABEZAS_T, batch_first=True)
        self.linear1, self.linear2 = nn.Linear(D_MODEL, D_FF), nn.Linear(D_FF, D_MODEL)
        self.norm1, self.norm2, self.norm3 = nn.LayerNorm(D_MODEL), nn.LayerNorm(D_MODEL), nn.LayerNorm(D_MODEL)


class Transcriptor(nn.Module):
    """Codificador: CNN por beat + embeddings de posición del beat y de fase en el compás + Transformer de 6 capas.
    Decodificador: Transformer autoregresivo de 10 capas; cada paso suma al token su posición, la memoria alineada
    del beat actual y el sesgo del prefijo, y atiende a los beats con atención cruzada."""

    def __init__(self):
        super().__init__()
        self.frontend = _Frontend()
        self.beat_position_embedding = nn.Embedding(MAX_BEATS, D_MODEL)
        self.bar_phase_embedding = nn.Embedding(4, D_MODEL)
        capa = nn.TransformerEncoderLayer(D_MODEL, N_CABEZAS_T, D_FF, dropout=0.0, batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(capa, 6, enable_nested_tensor=False)
        self.encoder_norm = nn.LayerNorm(D_MODEL)
        self.aligned_state_proj = nn.Sequential(nn.LayerNorm(D_MODEL), nn.Linear(D_MODEL, D_MODEL))
        self.token_embedding = nn.Embedding(VOCAB, D_MODEL)
        self.token_position_embedding = nn.Embedding(MAX_TOKENS, D_MODEL)
        self.decoder_layers = nn.ModuleList(_CapaDecodificador() for _ in range(N_CAPAS))
        self.decoder_norm = nn.LayerNorm(D_MODEL)
        self.output_head = nn.Linear(D_MODEL, VOCAB)

    def codificar(self, beat_mel):
        """(1, n_beats, 5, 80, 32) -> memoria alineada (n_beats, 512) y K/V de la atención cruzada de cada capa del
        decodificador (capas, cabezas, n_beats, 64)."""
        n = beat_mel.shape[1]
        pos = torch.arange(n, device=beat_mel.device)
        x = self.frontend(beat_mel) + self.beat_position_embedding(pos) + self.bar_phase_embedding(pos % 4)
        memoria = self.encoder_norm(self.encoder(x))[0]
        ks, vs = [], []
        for capa in self.decoder_layers:
            w, b = capa.multihead_attn.in_proj_weight, capa.multihead_attn.in_proj_bias
            ks.append(F.linear(memoria, w[D_MODEL:2 * D_MODEL], b[D_MODEL:2 * D_MODEL]))
            vs.append(F.linear(memoria, w[2 * D_MODEL:], b[2 * D_MODEL:]))
        separar = lambda t: t.reshape(n, N_CABEZAS, DIM_CABEZA).transpose(0, 1)    # noqa: E731
        return self.aligned_state_proj(memoria), torch.stack([separar(k) for k in ks]), torch.stack([separar(v) for v in vs])

    def paso(self, token, paso, beat_idx, alineada, sesgo, cross_k, cross_v, cache_k, cache_v):
        """Un paso para un lote de secuencias: token y beat_idx (B,), sesgo (B, 512), cache_k/v (capas, B, cabezas,
        pasos, 64) donde se escribe la posición `paso`. Devuelve los logits (B, 150)."""
        x = (self.token_embedding(token) + self.token_position_embedding.weight[paso] + alineada[beat_idx] + sesgo)[:, None]
        lote = x.shape[0]
        for i, capa in enumerate(self.decoder_layers):
            # atención a los tokens anteriores (con el caché)
            q, k, v = F.linear(capa.norm1(x), capa.self_attn.in_proj_weight, capa.self_attn.in_proj_bias).chunk(3, -1)
            cache_k[i, :, :, paso] = k.reshape(lote, N_CABEZAS, DIM_CABEZA)
            cache_v[i, :, :, paso] = v.reshape(lote, N_CABEZAS, DIM_CABEZA)
            q = q.reshape(lote, 1, N_CABEZAS, DIM_CABEZA).transpose(1, 2)
            a = F.scaled_dot_product_attention(q, cache_k[i, :, :, :paso + 1], cache_v[i, :, :, :paso + 1])
            x = x + capa.self_attn.out_proj(a.transpose(1, 2).reshape(lote, 1, D_MODEL))
            # atención a los beats
            w, b = capa.multihead_attn.in_proj_weight, capa.multihead_attn.in_proj_bias
            q = F.linear(capa.norm2(x), w[:D_MODEL], b[:D_MODEL]).reshape(lote, 1, N_CABEZAS, DIM_CABEZA).transpose(1, 2)
            a = F.scaled_dot_product_attention(q, cross_k[i].expand(lote, -1, -1, -1), cross_v[i].expand(lote, -1, -1, -1))
            x = x + capa.multihead_attn.out_proj(a.transpose(1, 2).reshape(lote, 1, D_MODEL))
            # feed-forward
            x = x + capa.linear2(F.relu(capa.linear1(capa.norm3(x))))
        return self.output_head(self.decoder_norm(x))[:, 0]


# ----------------------------------------------------------------------

class Fretformer:
    def __init__(self, carpeta_modelos, dispositivo=None, log=print):
        from beat_this.model.beat_tracker import BeatThis
        from demucs.htdemucs import HTDemucs

        self.log = log or (lambda *a: None)
        self.dispositivo = torch.device(dispositivo or ("cuda" if torch.cuda.is_available() else "cpu"))
        # sin TF32 en las convoluciones: así los resultados son los mismos que los del motor original
        torch.backends.cudnn.allow_tf32 = False
        torch.backends.cuda.matmul.allow_tf32 = False

        def archivo(nombre):
            return os.path.join(carpeta_modelos, nombre)

        t0 = time.time()
        demucs = torch.load(archivo("htdemucs.pt"), map_location="cpu", weights_only=False)
        self.demucs = HTDemucs(*demucs["args"], **demucs["kwargs"])
        self.demucs.load_state_dict(demucs["state"])
        self.beat_this = BeatThis()
        self.beat_this.load_state_dict(torch.load(archivo("beat_this.pt"), map_location="cpu"))
        self.transcriptor = Transcriptor()
        self.transcriptor.load_state_dict(torch.load(archivo("transcriptor.pt"), map_location="cpu"))
        for modelo in (self.demucs, self.beat_this, self.transcriptor):
            modelo.to(self.dispositivo).eval()
        self.mel = {k: v.to(self.dispositivo) for k, v in torch.load(archivo("mel.pt"), map_location="cpu").items()}
        tablas = np.load(archivo("prefix_tables.npz"))
        self.tablas_descriptores = [tablas[f"descriptor_embedding_{k}"] for k in range(N_DESCRIPTORS)]
        self.log(f"modelos cargados en {time.time() - t0:.1f} s ({self.dispositivo})")

    def liberar_memoria(self):
        """Devuelve al sistema la memoria de la GPU que PyTorch guarda para reusar (los modelos quedan cargados)."""
        if self.dispositivo.type == "cuda":
            torch.cuda.empty_cache()

    # ------------------------------------------------------------------
    # Espectrogramas (los mismos kernels de STFT y bancos mel que los grafos de Autochart)
    # ------------------------------------------------------------------

    def _mel_transcriptor(self, mono):
        """Log-mel en dB absolutos (estilo librosa: n_fft 2048, hop 512, 80 mels) -> (80, frames)."""
        x = F.pad(torch.from_numpy(np.array(mono, dtype=np.float32)).to(self.dispositivo)[None, None], (1024, 1024))
        y = F.conv1d(x, self.mel["transcriptor_kernel"], stride=512)[0]
        potencia = y[:1025] ** 2 + y[1025:] ** 2
        return 10 * torch.log10(torch.clamp(self.mel["transcriptor_fb"] @ potencia, min=1e-12))

    def _mel_beats(self, mono):
        """Log-mel de Beat This (n_fft 1024, hop 441, 128 mels, log1p(1000 x)) -> (frames, 128)."""
        x = F.pad(torch.from_numpy(np.array(mono, dtype=np.float32)).to(self.dispositivo)[None, None], (512, 512), mode="reflect")
        y = F.conv1d(x, self.mel["beat_kernel"], stride=441)[0]
        magnitud = torch.sqrt(y[:513] ** 2 + y[513:] ** 2)
        return torch.log1p(1000 * (magnitud.T @ self.mel["beat_fb"]))

    # ------------------------------------------------------------------
    # Etapas
    # ------------------------------------------------------------------

    @torch.no_grad()
    def separar(self, mezcla, progreso=None):
        """mezcla: (frames, 2) a 44100 Hz -> {fuente: (frames, 2)}. `progreso(fraccion)` tras cada segmento."""
        from demucs.apply import apply_model
        x = torch.from_numpy(np.ascontiguousarray(mezcla.T))[None]
        total = x.shape[-1]

        def aviso(d):
            if progreso and d.get("state") == "end":
                progreso(min(1.0, (d["segment_offset"] + DEMUCS_SEGMENTO) / total))

        y = apply_model(self.demucs, x, shifts=0, split=True, overlap=DEMUCS_SOLAPAMIENTO, transition_power=1.0,
                        device=self.dispositivo, callback=aviso)[0].cpu().numpy()
        return {nombre: y[i].T for i, nombre in enumerate(self.demucs.sources)}

    @torch.no_grad()
    def detectar_beats(self, mono22):
        """Grilla de beats suavizada y con beats de entrada (lo que usa el transcriptor)."""
        mel = self._mel_beats(mono22)
        n = mel.shape[0]
        paso = BEAT_CHUNK - 2 * BEAT_BORDE
        inicios = list(range(-BEAT_BORDE, n - BEAT_BORDE, paso)) or [-BEAT_BORDE]
        if n > paso:
            inicios[-1] = n - (BEAT_CHUNK - BEAT_BORDE)
        trozos = torch.zeros(len(inicios), BEAT_CHUNK, 128, device=self.dispositivo)
        for k, inicio in enumerate(inicios):
            a, b = max(inicio, 0), min(inicio + BEAT_CHUNK, n)
            trozos[k, max(0, -inicio):max(0, -inicio) + (b - a)] = mel[a:b]
        salida = self.beat_this(trozos)          # todos los trozos juntos: cada uno se procesa por separado
        logits_beat = salida["beat"].cpu().numpy()
        beat = np.full(n, -1000.0, dtype=np.float32)
        for k in reversed(range(len(inicios))):  # "keep_first": los primeros trozos pisan a los siguientes
            d0, d1 = inicios[k] + BEAT_BORDE, inicios[k] + BEAT_CHUNK - BEAT_BORDE
            a, b = max(0, d0), min(n, d1)
            if b > a:
                beat[a:b] = logits_beat[k, BEAT_BORDE + a - d0:BEAT_BORDE + b - d0]
        crudos = np.array(_deduplicar(_picos(beat))) / BEAT_FPS
        if len(crudos) < 2:
            return crudos
        t = _suavizar(_rellenar_faltantes(_quitar_espurios(crudos)))
        return _agregar_entrada(t)[0]

    @torch.no_grad()
    def mel_por_beat(self, mono22, fuentes22, beats, duracion):
        comun = max(len(mono22), *(len(v) for v in fuentes22.values()))

        def rellenar(v):
            return np.pad(v, (0, comun - len(v))).astype(np.float32)

        canales = {"full": rellenar(mono22), **{k: rellenar(fuentes22[k]) for k in ("drums", "bass", "vocals", "other")}}
        canales["non_drums"] = canales["bass"] + canales["vocals"] + canales["other"]
        mels = {k: self._mel_transcriptor(v) for k, v in canales.items()}
        referencia = max(float(m.max()) for m in mels.values())
        orden = ["full", "drums", "bass", "vocals", "other"]
        n_frames = min(mels[k].shape[1] for k in orden)

        tope = 0
        for i in range(len(beats) - 1):
            if beats[i + 1] <= duracion:
                tope = i + 1
            else:
                break
        n_beats = max(0, min(len(beats) - 1, tope, MAX_BEATS))
        if n_beats < 1:
            raise ValueError("la canción no tiene beats")

        inicio, fin = beats[:n_beats], beats[1:n_beats + 1]
        f = (inicio[:, None] + (np.arange(FRAMES_POR_BEAT) + 0.5)[None] / FRAMES_POR_BEAT * (fin - inicio)[:, None])
        f = f / FRAME_DURACION
        i0_crudo = np.floor(f)
        i0 = torch.from_numpy(np.clip(i0_crudo, 0, n_frames - 1).astype(np.int64)).to(self.dispositivo)
        i1 = torch.clamp(i0 + 1, max=n_frames - 1)
        frac = torch.from_numpy((f - i0_crudo).astype(np.float32)).to(self.dispositivo)
        salida = torch.zeros(1, n_beats, 5, 80, FRAMES_POR_BEAT, device=self.dispositivo)
        for c, nombre in enumerate(orden):
            m = (torch.clamp(mels[nombre][:, :n_frames] - referencia, -80, 0) + 40) / 40
            salida[0, :, c] = (m[:, i0] * (1 - frac) + m[:, i1] * frac).permute(1, 0, 2)
        return salida, n_beats

    def _sesgo_prefijo(self, prefijo):
        """computePrefixBias de prefixTables.cjs, tal cual (los modelos se usaron así): para cada knob k busca en
        el prefijo un token en [8k, 8k + 8) -- sin sumar DESC_BASE -- y suma esa fila de su tabla, o la fila
        "auto" si no hay. En la práctica el knob 0 toma la fila 1 (por el token BOS) y los demás, "auto"."""
        sesgo = np.zeros(self.tablas_descriptores[0].shape[1], dtype=np.float32)
        for k, tabla in enumerate(self.tablas_descriptores):
            fila = next((t - DESC_BINS * k for t in prefijo[:8] if DESC_BINS * k <= t < DESC_BINS * (k + 1)), DESC_AUTO)
            sesgo += tabla[fila]
        return sesgo

    @torch.no_grad()
    def transcribir(self, mel_beats, n_beats, dificultades, temperatura=0.95, top_p=0.98, semilla=20260609,
                    knobs=None, guidance=2.0, max_tokens=MAX_TOKENS, progreso=None):
        """{dificultad: tokens}. `knobs`: dict opcional {speed, chords, technique, movement, repetition} -> 0..6.

        Con algún knob fijo, el motor original usa classifier-free guidance: una pasada con el prefijo pedido y
        otra con todo en "auto", y combina los logits. Acá las dos pasadas van en el mismo lote. Con todos los
        knobs en auto, las dos pasadas son idénticas y se hace una sola."""
        dev = self.dispositivo
        nombres_knobs = ["speed", "chords", "technique", "movement", "repetition"]
        bins = [DESC_AUTO if (knobs or {}).get(n) is None else max(0, min(6, int(knobs[n]))) for n in nombres_knobs]
        con_guidance = guidance > 1.0 and any(b != DESC_AUTO for b in bins)
        alineada, cross_k, cross_v = self.transcriptor.codificar(mel_beats)

        lote = len(dificultades)
        prefijos = [[BOS, DIFF_BASE + DIFICULTADES.index(d)] + [DESC_BASE + k * DESC_BINS + bins[k]
                                                                for k in range(N_DESCRIPTORS)] for d in dificultades]
        if con_guidance:     # filas extra con todo en auto
            prefijos += [[BOS, DIFF_BASE + DIFICULTADES.index(d)] + [DESC_BASE + k * DESC_BINS + DESC_AUTO
                                                                     for k in range(N_DESCRIPTORS)] for d in dificultades]
        filas = len(prefijos)
        sesgo = torch.from_numpy(np.stack([self._sesgo_prefijo(p) for p in prefijos])).to(dev)
        largo_prefijo = len(prefijos[0])

        tokens = [list(p) for p in prefijos[:lote]]
        rngs = [Mulberry32(semilla) for _ in dificultades]
        beats_emitidos = [0] * lote
        terminado = [False] * lote
        siguiente = [PAD] * lote
        # caché de atención en la GPU; crece de a bloques si hace falta
        capacidad = 2048
        cache_k = torch.zeros(N_CAPAS, filas, N_CABEZAS, capacidad, DIM_CABEZA, device=dev)
        cache_v = torch.zeros_like(cache_k)

        for paso in range(max_tokens):
            if paso == capacidad:
                capacidad = min(2 * capacidad, MAX_TOKENS)
                extra = capacidad - cache_k.shape[3]
                cache_k = torch.cat([cache_k, cache_k.new_zeros(*cache_k.shape[:3], extra, DIM_CABEZA)], dim=3)
                cache_v = torch.cat([cache_v, cache_v.new_zeros(*cache_v.shape[:3], extra, DIM_CABEZA)], dim=3)
            token = torch.tensor([prefijos[f][paso] if paso < largo_prefijo else siguiente[f % lote] for f in range(filas)],
                                 device=dev)
            beat_idx = torch.tensor([min(max(beats_emitidos[f % lote] - 1, 0), max(n_beats - 1, 0)) for f in range(filas)],
                                    device=dev)
            logits = self.transcriptor.paso(token, paso, beat_idx, alineada, sesgo, cross_k, cross_v, cache_k, cache_v)
            logits = logits.float().cpu().numpy()
            if con_guidance:
                cond, incond = logits[:lote], logits[lote:]
                logits = (incond + np.float32(guidance) * (cond - incond)).astype(np.float32)

            for b in range(lote):
                if terminado[b]:
                    continue
                elegido = _muestrear(logits[b], temperatura, top_p, rngs[b], n_beats, beats_emitidos[b])
                tokens[b].append(elegido)
                siguiente[b] = elegido
                if elegido == BEAT:
                    beats_emitidos[b] += 1
                elif elegido == EOS:
                    terminado[b] = True
            if progreso and paso % 8 == 0:
                progreso(sum(1.0 if terminado[b] else beats_emitidos[b] / n_beats for b in range(lote)) / lote)
            if all(terminado):
                break
        return {d: tokens[b] for b, d in enumerate(dificultades)}

    # ------------------------------------------------------------------

    def generar(self, ruta_audio, dificultades=("expert", "hard", "medium", "easy"), temperatura=0.95, top_p=0.98,
                semilla=20260609, cache=None, knobs=None, guidance=2.0, progreso=None):
        """{dificultad: [Nota]} y los tiempos de cada etapa. `cache` (carpeta) guarda la separación y la grilla.

        `progreso(etapa, fraccion)` se llama durante la generación, con etapa "separacion", "beats" o
        "transcripcion" y la fracción de esa etapa completada (entre 0 y 1)."""
        avisar = progreso or (lambda etapa, fraccion: None)
        tiempos = {}
        t0 = time.time()
        mezcla = decodificar(ruta_audio, 44100, 2)
        mono22 = decodificar(ruta_audio, 22050, 1)[:, 0]
        estereo22 = decodificar(ruta_audio, 22050, 2)
        tiempos["audio"] = time.time() - t0

        archivo_cache = None
        if cache:
            os.makedirs(cache, exist_ok=True)
            archivo_cache = os.path.join(cache, os.path.splitext(os.path.basename(ruta_audio))[0] + ".npz")
        if archivo_cache and os.path.exists(archivo_cache):
            datos = np.load(archivo_cache)
            fuentes22 = {k: datos[k] for k in ("drums", "bass", "vocals", "other")}
            beats = datos["beats"]
            tiempos["demucs"] = tiempos["beats"] = 0.0
        else:
            t0 = time.time()
            fuentes = self.separar(mezcla, lambda f: avisar("separacion", f))
            fuentes22 = {k: remuestrear_estereo(v, 44100, 22050).mean(axis=1) for k, v in fuentes.items()}
            tiempos["demucs"] = time.time() - t0
            t0 = time.time()
            avisar("beats", 0.0)
            beats = self.detectar_beats(mono22)
            tiempos["beats"] = time.time() - t0
            if archivo_cache:
                np.savez_compressed(archivo_cache, beats=beats, **fuentes22)

        t0 = time.time()
        full22 = (0.5 * (estereo22[:, 0] + estereo22[:, 1])).astype(np.float32)
        mel_beats, n_beats = self.mel_por_beat(full22, fuentes22, beats, len(estereo22) / 22050)
        avisar("beats", 1.0)
        tiempos["mel"] = time.time() - t0

        t0 = time.time()
        tokens = self.transcribir(mel_beats, n_beats, list(dificultades), temperatura, top_p, semilla, knobs, guidance,
                                  progreso=lambda f: avisar("transcripcion", f))
        tiempos["transcripcion"] = time.time() - t0
        charts = {d: eventos_a_notas(decodificar_tokens(t), beats) for d, t in tokens.items()}
        return charts, {"beats": beats, "n_beats": n_beats, "tiempos": tiempos,
                        "tokens": {d: len(t) for d, t in tokens.items()}}

