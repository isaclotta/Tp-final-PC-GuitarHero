"""Estructuras que devuelve autochart.generar."""

import statistics
from dataclasses import dataclass


@dataclass(frozen=True)
class Nota:
    """Una nota (o acorde) del chart. Los trastes van de 0 (verde) a 4 (naranja)."""
    tiempo: float           # segundos desde el inicio del audio
    trastes: tuple          # trastes que se tocan juntos (las notas "al aire" de Guitar Hero vienen en el 0)
    duracion: float         # segundos que se mantiene (0 = nota corta)


@dataclass(frozen=True)
class Resultado:
    """Lo que genera la red para una canción."""
    notas: dict             # {dificultad: [Nota, ...]} ordenadas por tiempo
    beats: tuple            # instante de cada beat de la canción, en segundos

    @property
    def duracion_beat(self):
        """Duración típica de un beat, en segundos (60 / bpm)."""
        return statistics.median(b - a for a, b in zip(self.beats, self.beats[1:]))
