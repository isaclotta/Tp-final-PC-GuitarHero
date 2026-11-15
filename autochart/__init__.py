"""autochart: genera el nivel de guitarra de una canción con una red neuronal. Recibe la ruta de un archivo de
audio y devuelve las notas del nivel experto y los instantes de los beats. No sabe nada del juego.

    import autochart

    resultado = autochart.generar("canciones/Rock/cancion.wav")
    print(resultado.beats[:4])
    for nota in resultado.notas["experto"]:
        print(nota.tiempo, nota.trastes, nota.duracion)

- generar(ruta_audio, dificultades=("experto",), progreso=None) -> Resultado
- Resultado.notas: {dificultad: [Nota, ...]} y Resultado.beats: instante de cada beat (más duracion_beat)
- Nota: tiempo, trastes (0 a 4), duracion (0 = corta)
- progreso(fraccion, texto): función opcional que se llama mientras se genera; si lanza una excepción, se cancela
- disponible(): si están instaladas las dependencias y los modelos

generar no escribe ningún archivo: guardar el resultado para no volver a generarlo cada vez queda a cargo de quien
lo usa. La misma canción da siempre las mismas notas. Sin placa de video NVIDIA, generar una canción tarda más o
menos lo que dura la canción; con una placa NVIDIA, mucho menos.

Basado en Autochart (https://github.com/dvar0/autochart, AGPL-3.0), con sus modelos Fretformer v1 (pesos
CC BY-NC-SA 4.0), Demucs y Beat This (MIT). Requiere PyTorch, los paquetes demucs y beat_this, y ffmpeg.
"""

from .api import DIFICULTADES, disponible, generar
from .tipos import Nota, Resultado

__all__ = ["DIFICULTADES", "Nota", "Resultado", "disponible", "generar"]
