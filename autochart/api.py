"""Implementación de la API de autochart (ver __init__.py)."""

import importlib.util
import os
import shutil

from .tipos import Resultado

CARPETA_MODELOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "modelos")
DIFICULTADES = ("facil", "medio", "dificil", "experto")
_NOMBRES_MODELO = {"facil": "easy", "medio": "medium", "dificil": "hard", "experto": "expert"}

# Etapas de la generación: (texto, desde qué fracción del total, qué fracción del total ocupa), según lo que tarda
# cada una en una canción típica
_ETAPAS = {
    "separacion": ("Separando los instrumentos", 0.0, 0.47),
    "beats": ("Buscando el pulso", 0.47, 0.05),
    "transcripcion": ("Escribiendo las notas", 0.52, 0.48),
}

_red = None     # los modelos se cargan la primera vez que se genera y quedan cargados


def disponible():
    """True si se puede generar: están PyTorch, demucs, beat_this, ffmpeg y los modelos."""
    paquetes = all(importlib.util.find_spec(p) is not None for p in ("torch", "demucs", "beat_this"))
    modelos = os.path.exists(os.path.join(CARPETA_MODELOS, "transcriptor.pt"))
    return paquetes and modelos and shutil.which("ffmpeg") is not None


def generar(ruta_audio, dificultades=("experto",), progreso=None):
    """Genera con la red las notas de guitarra de la canción, en las dificultades pedidas (solo el experto, por
    defecto).

    `progreso(fraccion, texto)`, opcional, se llama mientras tanto con la fracción completada (de 0 a 1) y qué se
    está haciendo. Si lanza una excepción, la generación se interrumpe con esa excepción (sirve para cancelar).
    Devuelve un Resultado. La misma canción da siempre las mismas notas."""
    global _red
    desconocidas = [d for d in dificultades if d not in _NOMBRES_MODELO]
    if desconocidas:
        raise ValueError(f"dificultades desconocidas: {desconocidas} (las válidas son {list(DIFICULTADES)})")
    if not os.path.exists(ruta_audio):
        raise FileNotFoundError(ruta_audio)

    def avisar(etapa, fraccion):
        if progreso:
            texto, desde, peso = _ETAPAS[etapa]
            progreso(desde + peso * fraccion, texto)

    if _red is None:
        if progreso:
            progreso(0.0, "Cargando la red neuronal")
        from .modelo import Fretformer      # recién acá se importa PyTorch
        _red = Fretformer(CARPETA_MODELOS, log=None)
    try:
        # temperatura 0 (greedy): en cada paso la red elige el símbolo más probable, sin azar
        charts, info = _red.generar(ruta_audio, [_NOMBRES_MODELO[d] for d in dificultades], temperatura=0,
                                    progreso=avisar)
    finally:
        _red.liberar_memoria()      # la memoria de la GPU usada al generar vuelve al sistema
    return Resultado(notas={d: charts[_NOMBRES_MODELO[d]] for d in dificultades},
                     beats=tuple(round(float(b), 4) for b in info["beats"]))
