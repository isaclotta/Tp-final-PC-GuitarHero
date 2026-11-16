import pygame
from puntuacion import SistemaPuntuacion, GestorPuntajes


class NotaEnJuego:
    """Representa una nota individual en un solo carril durante la partida."""

    def __init__(self, tiempo: float, carril: int, duracion: float = 0.0) -> None:
        """Crea la nota con su instante objetivo, su carril (0 a 4) y su duración"""
        self.tiempo = float(tiempo)          # Instante exacto en que llega a la línea de golpe (segundos)
        self.carril = int(carril)            # Carril del 0 al 4 (Verde, Rojo, Amarillo, Azul, Naranja)
        self.duracion = float(duracion)      # 0.0 si es corta; > 0.0 si es nota larga
        self.tiempo_fin = self.tiempo + self.duracion

        # Estados de juicio de la nota
        self.juzgada = False                 # True cuando ya fue tocada (Perfecto/Bien) o pasó (Fallada)
        self.resultado = None                # "perfecto", "bien" o "fallada"
        self.manteniendo = False             # True mientras el jugador sostiene una nota larga activa
        self.larga_finalizada = False        # True cuando la nota larga terminó (completada o cortada)
        self.completada = False              # True si la nota larga se sostuvo hasta el final

    def es_larga(self) -> bool:
        """Indica si la nota tiene duración mayor a cero."""
        return self.duracion > 0.0


class Juego:
    """Clase principal de este código: sincroniza notas, evalúa teclas y gestiona estados y puntajes."""

    # Mapeo de teclas A, S, D, F y G con los carriles 0, 1, 2, 3 y 4 respectivamente
    TECLAS_CARRIL = {
        pygame.K_a: 0,
        pygame.K_s: 1,
        pygame.K_d: 2,
        pygame.K_f: 3,
        pygame.K_g: 4,
    }

    # Constantes temporales de la consigna (en segundos)
    TIEMPO_CAIDA = 1.5              # Cada nota tarda 1,5 s desde que aparece arriba hasta la línea de golpe
    CUENTA_REGRESIVA = 3.0          # 3 segundos antes de que empiece la música
    VENTANA_PERFECTO = 0.050        # Hasta 50 ms
    VENTANA_BIEN = 0.100            # Más de 50 ms y hasta 100 ms
    MARGEN_FIN_LARGA = 0.100        # Si suelta faltando 100 ms o menos para el final, se considera completada
    MARGEN_FIN_CANCION = 1.5        # Tiempo extra tras la última nota si el audio ya terminó o no se controla

    # Estados posibles de la partida
    ESTADO_CUENTA_REGRESIVA = "cuenta_regresiva"
    ESTADO_JUGANDO = "jugando"
    ESTADO_PAUSADO = "pausado"
    ESTADO_TERMINADO = "terminado"

    def __init__(
        self,
        ruta_cancion: str,
        dificultad: str,
        notas_nivel: list,
        duracion_cancion: float = 0.0,
    ) -> None:
        """
        Inicializa una partida nueva.
        - ruta_cancion: ruta al archivo .wav (ej. 'canciones/Rock/believer.wav')
        - dificultad: 'facil', 'medio', 'dificil' o 'experto'
        - notas_nivel: lista de objetos Nota(tiempo, trastes, duracion)
        - duracion_cancion: duración total del audio en segundos
        """
        self.ruta_cancion = ruta_cancion
        self.dificultad = dificultad
        self.duracion_cancion = float(duracion_cancion)

        # Acordes separados a notas individuales por carril para juzgar cada tecla de forma independiente
        self.notas: list[NotaEnJuego] = []
        self.notas_por_carril: list[list[NotaEnJuego]] = [[] for a in range(5)]
        self._cargar_notas(notas_nivel)

        # Sistema de puntuación y el gestor de récords
        self.puntuacion = SistemaPuntuacion(total_notas=len(self.notas))
        self.gestor_puntajes = GestorPuntajes()
        self.record_anterior = self.gestor_puntajes.obtener_record(ruta_cancion, dificultad)

        # Variables de control de tiempo real (en milisegundos de pygame.time.get_ticks)
        self.estado = self.ESTADO_CUENTA_REGRESIVA
        self.tiempo_inicio_ms = pygame.time.get_ticks()
        self.tiempo_pausado_acumulado_ms = 0
        self.inicio_pausa_ms = None

        self.tiempo_cancion = -self.CUENTA_REGRESIVA  # Comienza en -3 s y al llegar a 0 s, inicia la música
        self.ultimo_tiempo_cancion = self.tiempo_cancion
        self.musica_iniciada = False  # Valor para avisar que se debe arrancar el WAV en t=0

        # Estado de teclas presionadas actualmente por carril (0 a 4)
        self.teclas_presionadas = [False, False, False, False, False]

        # Último evento de chequeo por cada carril para que la interfaz pueda mostrar el resultado ("Perfecto", "Bien", etc.)
        self.ultimo_feedback_carril: list[str | None] = [None, None, None, None, None]

        # Resultados finales de la partida
        self.ganada = False
        self.resultados_finales: dict | None = None

    def _cargar_notas(self, notas_nivel: list) -> None:
        """Convierte las notas recibidas (con atributo .trastes o nombre 'trastes') en objetos de NotaEnJuego."""
        for item in notas_nivel:
            # Soporta tanto los objetos Nota de autochart como diccionarios
            if isinstance(item, dict):
                tiempo = item["tiempo"]
                trastes = item["trastes"]
                duracion = item.get("duracion", 0.0)
            else:
                tiempo = item.tiempo
                trastes = item.trastes
                duracion = getattr(item, "duracion", 0.0)

            for carril in trastes:
                if 0 <= carril <= 4:
                    nota = NotaEnJuego(tiempo=tiempo, carril=carril, duracion=duracion)
                    self.notas.append(nota)
                    self.notas_por_carril[carril].append(nota)

        # Orden cronológico para optimizar búsquedas y detección de fallos
        self.notas.sort(key=lambda n: n.tiempo)
        for carril in range(5):
            self.notas_por_carril[carril].sort(key=lambda n: n.tiempo)

    def tiempo_actual(self) -> float:
        """Calcula el tiempo exacto de la canción en segundos descontando la cuenta regresiva y las pausas."""
        ahora_ms = pygame.time.get_ticks()
        transcurrido_ms = ahora_ms - self.tiempo_inicio_ms - self.tiempo_pausado_acumulado_ms
        return (transcurrido_ms / 1000.0) - self.CUENTA_REGRESIVA

    def pausar(self) -> None:
        """Pausa la partida y registra el instante en que se pausó para no desincronizar las notas."""
        if self.estado in (self.ESTADO_CUENTA_REGRESIVA, self.ESTADO_JUGANDO):
            self.estado_previo_pausa = self.estado
            self.estado = self.ESTADO_PAUSADO
            self.inicio_pausa_ms = pygame.time.get_ticks()

    def reanudar(self) -> None:
        """Reanuda la partida sumando el tiempo que estuvo pausada al acumulador de pausas."""
        if self.estado == self.ESTADO_PAUSADO and self.inicio_pausa_ms is not None:
            duracion_pausa_ms = pygame.time.get_ticks() - self.inicio_pausa_ms
            self.tiempo_pausado_acumulado_ms += duracion_pausa_ms
            self.inicio_pausa_ms = None
            self.estado = self.estado_previo_pausa

    def manejar_evento(self, evento: pygame.event.Event) -> None:
        """Procesa las pulsaciones y liberaciones de las teclas A, S, D, F y G durante la partida."""
        if self.estado not in (self.ESTADO_CUENTA_REGRESIVA, self.ESTADO_JUGANDO):
            return

        if evento.type == pygame.KEYDOWN:
            if evento.key in self.TECLAS_CARRIL:
                carril = self.TECLAS_CARRIL[evento.key]
                self.teclas_presionadas[carril] = True
                # Solo se evalúan los golpes cuando terminó la cuenta regresiva (o dentro de la ventana de la 1ra nota)
                if self.estado == self.ESTADO_JUGANDO or self.tiempo_cancion >= -self.VENTANA_BIEN:
                    self.evaluar_pulsacion(carril)

        elif evento.type == pygame.KEYUP:
            if evento.key in self.TECLAS_CARRIL:
                carril = self.TECLAS_CARRIL[evento.key]
                self.teclas_presionadas[carril] = False
                self.evaluar_liberacion_tecla(carril)

    def evaluar_pulsacion(self, carril: int) -> None:
        """Busca la nota no revisada más cercana en el carril y determina si es Perfecto, Bien o Nota falsa."""
        nota_mas_cercana = None
        menor_diferencia = float("inf")

        for nota in self.notas_por_carril[carril]:
            if nota.juzgada:
                continue
            diferencia = abs(self.tiempo_cancion - nota.tiempo)
            if diferencia < menor_diferencia:
                menor_diferencia = diferencia
                nota_mas_cercana = nota
            elif nota.tiempo > self.tiempo_cancion + self.VENTANA_BIEN:
                break  # Como están ordenadas por tiempo no hace falta seguir buscando

        if nota_mas_cercana is not None and menor_diferencia <= self.VENTANA_BIEN:
            nota_mas_cercana.juzgada = True
            if menor_diferencia <= self.VENTANA_PERFECTO:
                nota_mas_cercana.resultado = "perfecto"
                self.puntuacion.registrar_perfecto()
                self.ultimo_feedback_carril[carril] = "Perfecto"
            else:
                nota_mas_cercana.resultado = "bien"
                self.puntuacion.registrar_bien()
                self.ultimo_feedback_carril[carril] = "Bien"

            # Si es una nota larga, queda activa mientras el jugador mantenga la tecla presionada
            if nota_mas_cercana.es_larga():
                nota_mas_cercana.manteniendo = True
        else:
            # No hay ninguna nota pendiente a 100 ms o menos -> Nota falsa
            self.puntuacion.registrar_nota_falsa()
            self.ultimo_feedback_carril[carril] = "Nota falsa"

    def evaluar_liberacion_tecla(self, carril: int) -> None:
        """Verifica si el jugador soltó una nota larga antes de tiempo o dentro del margen de completado."""
        for nota in self.notas_por_carril[carril]:
            if nota.manteniendo and not nota.larga_finalizada:
                tiempo_restante = nota.tiempo_fin - self.tiempo_cancion
                nota.manteniendo = False
                nota.larga_finalizada = True

                if tiempo_restante <= self.MARGEN_FIN_LARGA:
                    # La soltó faltando 100 ms o menos: se considera completada
                    nota.completada = True
                    self.puntuacion.registrar_nota_larga_completada()
                else:
                    # La soltó antes de tiempo: queda cortada (deja de sumar puntos pero NO pierde el combo)
                    nota.completada = False

    def actualizar(self, musica_reproduciendo: bool = True) -> dict:
        """
        Actualiza el estado de la partida en cada frame.
        - musica_reproduciendo: booleano que la interfaz puede pasar (ejemplo: pygame.mixer.music.get_busy()).
        Devuelve un diccionario con información útil para la interfaz (por ejemplo, si debe iniciar la música).
        """
        eventos_motor = {"iniciar_musica": False}

        if self.estado in (self.ESTADO_PAUSADO, self.ESTADO_TERMINADO):
            return eventos_motor

        # Actualización del reloj sincronizado
        self.ultimo_tiempo_cancion = self.tiempo_cancion
        self.tiempo_cancion = self._calcular_tiempo_actual()
        dt = max(0.0, self.tiempo_cancion - self.ultimo_tiempo_cancion)

        # Transición de cuenta regresiva a partida activa en t >= 0.0
        if self.estado == self.ESTADO_CUENTA_REGRESIVA and self.tiempo_cancion >= 0.0:
            self.estado = self.ESTADO_JUGANDO
            if not self.musica_iniciada:
                self.musica_iniciada = True
                eventos_motor["iniciar_musica"] = True

        # Detectar notas que pasaron más de 100 ms sin ser tocadas -> Fallada
        for nota in self.notas:
            if not nota.juzgada and (self.tiempo_cancion - nota.tiempo) > self.VENTANA_BIEN:
                nota.juzgada = True
                nota.resultado = "fallada"
                if nota.es_larga():
                    nota.larga_finalizada = True  # Si el comienzo fue fallada, toda la nota larga es fallada
                self.puntuacion.registrar_fallada()
                self.ultimo_feedback_carril[nota.carril] = "Fallada"

        # Actualizar notas largas activas que se están manteniendo presionadas
        hay_nota_larga_activa = False
        for nota in self.notas:
            if nota.manteniendo and not nota.larga_finalizada:
                if self.tiempo_cancion >= nota.tiempo_fin:
                    # Si llegó al final de la nota sin soltarla, suma la fracción restante y se completa
                    tiempo_util = max(0.0, nota.tiempo_fin - self.ultimo_tiempo_cancion)
                    self.puntuacion.sumar_puntos_nota_larga(tiempo_util)
                    nota.manteniendo = False
                    nota.larga_finalizada = True
                    nota.completada = True
                    self.puntuacion.registrar_nota_larga_completada()
                elif self.teclas_presionadas[nota.carril]:
                    # Si sigue manteniendo la tecla, suma 100 pts/s * multiplicador
                    self.puntuacion.sumar_puntos_nota_larga(dt)
                    hay_nota_larga_activa = True
                else:
                    # Por si se perdió el evento KEYUP
                    self.evaluar_liberacion_tecla(nota.carril)

        # Comprobar derrota si la energía llegó a 0
        if self.puntuacion.esta_derrotado():
            self.finalizar_partida(ganada=False)
            return eventos_motor

        # Comprobar victoria / finalización normal de la canción
        todas_juzgadas = all(nota.juzgada for nota in self.notas)
        if todas_juzgadas and not hay_nota_larga_activa and self.estado == self.ESTADO_JUGANDO:
            tiempo_ultima_nota = self.notas[-1].tiempo_fin if self.notas else 0.0
            paso_margen_final = self.tiempo_cancion >= (tiempo_ultima_nota + self.MARGEN_FIN_CANCION)
            termino_audio = (
                (self.duracion_cancion > 0.0 and self.tiempo_cancion >= self.duracion_cancion)
                or not musica_reproduciendo
            )
            if termino_audio or paso_margen_final:
                self.finalizar_partida(ganada=True)

        return eventos_motor

    def finalizar_partida(self, ganada: bool) -> None:
        """Cierra la partida, calcula las estadísticas finales y guarda el puntaje si no se perdió."""
        self.estado = self.ESTADO_TERMINADO
        self.ganada = ganada

        puntaje_final = self.puntuacion.obtener_puntaje_entero()
        precision = self.puntuacion.calcular_precision()
        estrellas = self.puntuacion.calcular_estrellas(ganada)
        nuevo_record = ganada and (puntaje_final > self.record_anterior)

        if ganada:
            self.gestor_puntajes.guardar_partida(
                ruta_cancion=self.ruta_cancion,
                dificultad=self.dificultad,
                puntaje=puntaje_final,
                precision=precision,
            )

        self.resultados_finales = {
            "ganada": ganada,
            "puntaje": puntaje_final,
            "precision": precision,
            "precision_porcentaje": round(precision * 100, 1),
            "perfectos": self.puntuacion.perfectos,
            "buenos": self.puntuacion.buenos,
            "falladas": self.puntuacion.falladas,
            "notas_falsas": self.puntuacion.notas_falsas,
            "largas_completadas": self.puntuacion.largas_completadas,
            "combo_maximo": self.puntuacion.combo_maximo,
            "estrellas": estrellas,
            "nuevo_record": nuevo_record,
            "record_anterior": self.record_anterior,
        }

    def obtener_notas_visibles(self) -> list[dict]:
        """ Devuelve las notas que están en pantalla con su progreso vertical normalizado (0.0 arriba, 1.0 línea de golpe) para que la interfaz las dibuje fácilmente en cualquier resolución"""
        visibles = []
        for nota in self.notas:
            # No dibujar notas cortas ya acertadas, ni notas largas ya finalizadas
            if nota.juzgada and nota.resultado in ("perfecto", "bien") and not nota.es_larga():
                continue
            if nota.es_larga() and nota.larga_finalizada:
                continue

            # La nota aparece 1.5 segundos antes de su tiempo y llega a progreso 1.0 en nota.tiempo
            progreso_inicio = 1.0 - (nota.tiempo - self.tiempo_cancion) / self.TIEMPO_CAIDA
            progreso_fin = 1.0 - (nota.tiempo_fin - self.tiempo_cancion) / self.TIEMPO_CAIDA

            # Si la nota todavía no apareció en pantalla (< 0.0) o ya pasó de largo por abajo (> 1.2), no se devuelve
            if progreso_fin < 0.0 or progreso_inicio > 1.2:
                continue

            visibles.append({
                "nota": nota,
                "carril": nota.carril,
                "progreso_inicio": progreso_inicio,  # 0.0 = borde superior, 1.0 = línea de golpe
                "progreso_fin": progreso_fin,        # Para calcular el largo de la estela en notas largas
                "es_larga": nota.es_larga(),
                "manteniendo": nota.manteniendo,
                "fallada": nota.resultado == "fallada",
            })
        return visibles

    def cuenta_regresiva_entera(self) -> int:
        """Devuelve 3, 2 o 1 durante la cuenta regresiva inicial (0 cuando ya empezó)."""
        if self.tiempo_cancion >= 0.0:
            return 0
        return min(3, int(-self.tiempo_cancion) + 1)