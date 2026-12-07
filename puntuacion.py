# es la vista grafica, dibuja la perspectiva, barra de energia, y los botones

import csv
import os
from datetime import datetime


class SistemaPuntuacion:
    """Administra el puntaje, el combo, el multiplicador, la energía y las estadísticas de una partida."""

    # Constantes definidas por la consigna
    PUNTOS_PERFECTO = 100
    PUNTOS_BIEN = 50
    PUNTOS_POR_SEGUNDO_LARGA = 100

    ENERGIA_INICIAL = 50.0
    ENERGIA_MIN = 0.0
    ENERGIA_MAX = 100.0

    ENERGIA_PERFECTO = 2.0
    ENERGIA_BIEN = 1.0
    ENERGIA_LARGA_COMPLETADA = 2.0
    ENERGIA_FALLADA = -6.0
    ENERGIA_FALSA = -3.0

    def __init__(self, total_notas: int) -> None:
        """Inicializa los contadores de puntaje, energía y estadísticas de la partida."""
        self.total_notas = total_notas  # Cantidad de notas individuales (cada nota de un acorde cuenta como 1)
        self.puntaje = 0.0  # Se acumula como float por los puntos continuos de notas largas y se redondea al mostrar
        self.combo = 0
        self.combo_maximo = 0
        self.energia = self.ENERGIA_INICIAL

        # Contadores de resultados
        self.perfectos = 0
        self.buenos = 0
        self.falladas = 0
        self.notas_falsas = 0
        self.largas_completadas = 0

    def obtener_multiplicador(self) -> int:
        """Calcula el multiplicador según el combo (1x, 2x, 3x o 4x a partir de 30 notas seguidas) y lo devuelve."""
        return min(4, 1 + self.combo // 10) # hace una division entera y cada 10 aciertos el multiplicador sube 1 hasta llegar al max de 4

    def cambio_energia(self, delta: float) -> None:
        """Suma o resta energía asegurando que nunca baje de 0 ni supere 100."""
        self.energia = max(self.ENERGIA_MIN, min(self.ENERGIA_MAX, self.energia + delta))

    def incrementar_combo(self) -> None:
        """Aumenta el combo en 1 y actualiza el combo máximo alcanzado en la partida."""
        self.combo += 1
        if self.combo > self.combo_maximo:
            self.combo_maximo = self.combo

# NEXT: funciones que registran cada puntaje esecifico segun los segundos correctos para cada
    def registro_perfecto(self) -> int:
        """Registra un 'Perfecto', suma puntos con el multiplicador anterior y sube la energía."""
        multiplicador = self.obtener_multiplicador()  # Se usa el combo anterior a esta nota
        puntos_ganados = self.PUNTOS_PERFECTO * multiplicador
        self.puntaje += puntos_ganados
        self.perfectos += 1
        self.incrementar_combo()
        self.cambio_energia(self.ENERGIA_PERFECTO)
        return puntos_ganados

    def registrar_bien(self) -> int:
        """Registra un 'Bien', suma puntos con el multiplicador anterior y sube la energía."""
        multiplicador = self.obtener_multiplicador()  # Se usa el combo anterior a esta nota
        puntos_ganados = self.PUNTOS_BIEN * multiplicador
        self.puntaje += puntos_ganados
        self.buenos += 1
        self.incrementar_combo()
        self.cambio_energia(self.ENERGIA_BIEN)
        return puntos_ganados

    def registrar_fallada(self) -> None:
        """Registra una nota que no se tocó a tiempo, reinicia el combo y penaliza la energía."""
        self.falladas += 1
        self.combo = 0
        self.cambio_energia(self.ENERGIA_FALLADA)

    def registrar_falsa(self) -> None: #este es malardo y lo sacaria si yo diseñas el juego
        """Registra una pulsación sin notas cerca, reinicia el combo y penaliza la energía."""
        self.notas_falsas += 1
        self.combo = 0
        self.cambio_energia(self.ENERGIA_FALSA)

    def puntos_nota_larga(self, dt_segundos: float) -> None:
        """Suma 100 puntos por segundo (multiplicado por el multiplicador actual) mientras se mantiene una nota larga."""
        if dt_segundos > 0:
            multiplicador = self.obtener_multiplicador()
            self.puntaje += self.PUNTOS_POR_SEGUNDO_LARGA * multiplicador * dt_segundos

    def registrar_larga_completada(self) -> None:
        """Da la bonificación de energía (+2) y aumenta el contador al completar una nota larga."""
        self.largas_completadas += 1
        self.cambio_energia(self.ENERGIA_LARGA_COMPLETADA)

    def derrotado(self) -> bool:
        """Devuelve True si la energía llegó a 0 (el público abuchea y termina la partida)."""
        return self.energia <= self.ENERGIA_MIN

    def calcular_precision(self) -> float: # este es re exigente a mi nunca me dio bien jajajaja
        """Calcula la precisión entre 0.0 y 1.0 usando la fórmula: (perfectos + 0.5 * buenos) / total_notas."""
        if self.total_notas <= 0:
            return 0.0
        return (self.perfectos + 0.5 * self.buenos) / self.total_notas

    def estrellas(self, ganada: bool) -> int: 
        """Devuelve la cantidad de estrellas (0 si perdió, o de 1 a 5 según el porcentaje de precisión)."""
        if not ganada:
            return 0
        precision = self.calcular_precision()
        if precision >= 0.95:
            return 5
        elif precision >= 0.85:
            return 4
        elif precision >= 0.70:
            return 3
        elif precision >= 0.50:
            return 2
        else:
            return 1

    def puntaje_entero(self) -> int:
        """Devuelve el puntaje final redondeado a entero."""
        return round(self.puntaje)


class GestorPuntajes: #no tiene representacion grafica, solo lee y escribe en el sistema de archivos
    """Gestiona la lectura, el cálculo de récords y el guardado de partidas en puntajes.csv."""

    ARCHIVO_CSV = "puntajes.csv"
    ENCABEZADOS = ["cancion", "dificultad", "puntaje", "precision", "fecha"]

    def __init__(self, ruta_csv: str = ARCHIVO_CSV) -> None:
        """Inicia el gestor con la ruta del archivo CSV de puntajes."""
        self.ruta_csv = ruta_csv

    def obtener_record(self, ruta_cancion: str, dificultad: str) -> int:
        """Lee puntajes.csv y devuelve el puntaje máximo para esa canción y dificultad (0 si no hay registros)."""
        if not os.path.isfile(self.ruta_csv):
            return 0

        nombre_cancion = os.path.basename(ruta_cancion)  # Extrae solo el nombre del archivo (ej: 'believer.wav')
        dificultad_norm = dificultad.strip().lower()
        record = 0

        with open(self.ruta_csv, mode="r", encoding="utf-8", newline="") as archivo:
            lector = csv.DictReader(archivo)
            for fila in lector:
                if (
                    fila.get("cancion") == nombre_cancion
                    and fila.get("dificultad", "").strip().lower() == dificultad_norm
                ):
                    try:
                        puntaje_fila = int(fila["puntaje"])
                        if puntaje_fila > record:
                            record = puntaje_fila
                    except (ValueError, KeyError):
                        continue  # Ignora filas corruptas si llegan a haber
        return record

    def obtener_records_cancion(self, ruta_cancion: str) -> dict[str, int]:
        """Devuelve un diccionario con los récords de las 4 dificultades en mayúsculas para select_dificultad."""
        return {
            dif: self.obtener_record(ruta_cancion, dif)
            for dif in ("FACIL", "MEDIO", "DIFICIL", "EXPERTO")
        }

    def guardar_partida(
        self, ruta_cancion: str, dificultad: str, puntaje: int, precision: float
    ) -> None:
        """Agrega una nueva línea en puntajes.csv para una partida terminada sin perder."""
        archivo_existe = os.path.isfile(self.ruta_csv)
        nombre_cancion = os.path.basename(ruta_cancion)
        dificultad_norm = dificultad.strip().lower()  # En CSV se guarda en minúsculas (facil, medio, dificil, experto)
        fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M")  # En el registro pone el tiemnpo actual, en el formato pedido: año-mes-día hora:minutos

        with open(self.ruta_csv, mode="a", encoding="utf-8", newline="") as archivo:
            escritor = csv.writer(archivo)
            if not archivo_existe or os.path.getsize(self.ruta_csv) == 0:
                escritor.writerow(self.ENCABEZADOS)  # Escribe cabecera si el archivo es nuevo o está vacío

            escritor.writerow([
                nombre_cancion,
                dificultad_norm,
                int(puntaje),
                f"{precision:.3f}",  # Precisión entre 0 y 1 con exactamente 3 decimales
                fecha_actual,
            ])
