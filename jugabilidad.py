"""
es logica: tiempos, deteccion de aciertos, sincronizacion
"""
import pygame
from puntuacion import SistemaPuntuacion, GestorPuntajes


class NotaEnJuego: # es el modelo de datos para cada nota en pantalla
    """Representa una nota individual en un solo carril durante la partida."""

    def __init__(self, tiempo: float, carril: int, duracion: float = 0.0) -> None: # guarda la informacion basica de la nota
        """Crea la nota con su instante objetivo, su carril (0 a 4) y su duración en segundos."""
        self.tiempo = float(tiempo)          # Instante exacto en que llega a la línea de golpe (segundos) y tiene que tocarse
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
    """Motor lógico de la partida: sincroniza notas, evalúa teclas y gestiona estados y puntajes."""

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
    ) -> None: # recibe los datos de una cancion y crea la lista de notas, conecta con el sistema puntuacion y prepara los relojes internos
        """
        Inicializa una partida nueva.
        - ruta_cancion: ruta al archivo .wav (ej. 'canciones/Rock/believer.wav')
        - dificultad: 'FACIL', 'MEDIO', 'DIFICIL' o 'EXPERTO'
        - notas_nivel: lista de tuplas (tiempo, carril, duracion) cargadas desde archivos/dificultades
        - duracion_cancion: duración total del audio en segundos
        """
        self.ruta_cancion = ruta_cancion
        self.dificultad = dificultad
        self.duracion_cancion = float(duracion_cancion)

        # Carga de notas individuales organizadas en general y por cada uno de los 5 carriles
        self.notas: list[NotaEnJuego] = []
        self.notas_por_carril: list[list[NotaEnJuego]] = [[] for a in range(5)]
        self._cargar_notas(notas_nivel)
        self.largas_totales = sum(1 for n in self.notas if n.es_larga())

        # Sistema de puntuación y gestor de récords
        self.puntuacion = SistemaPuntuacion(total_notas=len(self.notas))
        self.gestor_puntajes = GestorPuntajes()
        self.record_anterior = self.gestor_puntajes.obtener_record(ruta_cancion, dificultad)

        # Variables de control de tiempo real (en milisegundos de pygame.time.get_ticks)
        self.estado = self.ESTADO_CUENTA_REGRESIVA
        self.estado_previo_pausa = self.ESTADO_CUENTA_REGRESIVA
        self.tiempo_inicio_ms = pygame.time.get_ticks()
        self.tiempo_pausado_acumulado_ms = 0
        self.inicio_pausa_ms = None

        self.tiempo_cancion = -self.CUENTA_REGRESIVA  # Comienza en -3.0 s y al llegar a 0.0 s inicia la música
        self.ultimo_tiempo_cancion = self.tiempo_cancion
        self.musica_iniciada = False  # Bandera para avisar a main cuándo arrancar el WAV en t=0

        # Estado de teclas presionadas actualmente por carril (0 a 4)
        self.teclas_presionadas = [False, False, False, False, False]

        # Último resultado evaluado para feedback visual
        self.ultimo_mensaje = ""
        self.ultimo_feedback_carril: list[str | None] = [None, None, None, None, None]

        # Resultados finales de la partida
        self.ganada = False
        self.resultados_finales: dict | None = None

    def _cargar_notas(self, notas_nivel: list) -> None:
        """Convierte las tuplas (tiempo, carril, duracion) recibidas desde main en objetos NotaEnJuego."""
        for tiempo, carril, duracion in notas_nivel:
            if 0 <= carril <= 4:
                nota = NotaEnJuego(tiempo=tiempo, carril=carril, duracion=duracion)
                self.notas.append(nota)
                self.notas_por_carril[carril].append(nota)

        # Orden cronológico para optimizar búsquedas y detección de fallos
        self.notas.sort(key=lambda n: n.tiempo)
        for carril in range(5):
            self.notas_por_carril[carril].sort(key=lambda n: n.tiempo) # ordena por carril, hace que las busquedas sean rapidas y no recorra notas de otros carriles

    def tiempo_actual(self) -> float:
        """Calcula el tiempo exacto de la canción en segundos descontando la cuenta regresiva y las pausas."""
        ahora_ms = pygame.time.get_ticks()
        transcurrido_ms = ahora_ms - self.tiempo_inicio_ms - self.tiempo_pausado_acumulado_ms
        return (transcurrido_ms / 1000.0) - self.CUENTA_REGRESIVA

    def pausar(self) -> None:
        """Pausa el reloj de la partida y registra el instante de pausa para no desincronizar las notas.""" # para que las notas no se dessincronizen con la cancion cuano vuelva a jugar
        if self.estado in (self.ESTADO_CUENTA_REGRESIVA, self.ESTADO_JUGANDO):
            self.estado_previo_pausa = self.estado
            self.estado = self.ESTADO_PAUSADO
            self.inicio_pausa_ms = pygame.time.get_ticks()

    def reanudar(self) -> None:
        """Reanuda el reloj sumando la duración de la pausa al tiempo pausado acumulado.""" #para que las notas no se dessincronizen con la cancion cuano vuelva a jugar
        if self.estado == self.ESTADO_PAUSADO and self.inicio_pausa_ms is not None:
            duracion_pausa_ms = pygame.time.get_ticks() - self.inicio_pausa_ms
            self.tiempo_pausado_acumulado_ms += duracion_pausa_ms
            self.inicio_pausa_ms = None
            self.estado = self.estado_previo_pausa

    def manejar_evento(self, evento: pygame.event.Event) -> None: # registra cuando apretas o levantas el dedo de una tecla
        """Procesa las pulsaciones y liberaciones de las teclas A, S, D, F y G durante la partida."""
        if self.estado not in (self.ESTADO_CUENTA_REGRESIVA, self.ESTADO_JUGANDO):
            return

        if evento.type == pygame.KEYDOWN: # aprieto
            if evento.key in self.TECLAS_CARRIL:
                carril = self.TECLAS_CARRIL[evento.key]
                self.teclas_presionadas[carril] = True
                # Solo se evalúan golpes cuando terminó la cuenta regresiva (o en la ventana de la primera nota)
                if self.estado == self.ESTADO_JUGANDO or self.tiempo_cancion >= -self.VENTANA_BIEN:
                    self.evaluar_pulsacion(carril)

        elif evento.type == pygame.KEYUP: #levanto el dedo
            if evento.key in self.TECLAS_CARRIL:
                carril = self.TECLAS_CARRIL[evento.key]
                self.teclas_presionadas[carril] = False
                self.evaluar_liberacion_tecla(carril)

    def evaluar_pulsacion(self, carril: int) -> None: # se ejecuta cuando se presiona la tecla
        """Busca la nota pendiente más cercana en el carril y determina si es Perfecto, Bien o Nota falsa."""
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
                break  # Como están ordenadas por tiempo, no hace falta seguir buscando

        if nota_mas_cercana is not None and menor_diferencia <= self.VENTANA_BIEN:
            nota_mas_cercana.juzgada = True
            if menor_diferencia <= self.VENTANA_PERFECTO:
                nota_mas_cercana.resultado = "perfecto"
                self.puntuacion.registro_perfecto()
                self.ultimo_feedback_carril[carril] = "PERFECTO"
                self.ultimo_mensaje = "PERFECTO"
            else:
                nota_mas_cercana.resultado = "bien"
                self.puntuacion.registrar_bien()
                self.ultimo_feedback_carril[carril] = "BIEN"
                self.ultimo_mensaje = "BIEN"

            # Si es una nota larga, queda activa mientras el jugador mantenga la tecla presionada
            if nota_mas_cercana.es_larga():
                nota_mas_cercana.manteniendo = True
        else:
            # No hay ninguna nota pendiente a 100 ms o menos -> Nota falsa
            self.puntuacion.registrar_falsa()
            self.ultimo_feedback_carril[carril] = "NOTA FALSA"
            self.ultimo_mensaje = "NOTA FALSA"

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
                    self.puntuacion.registrar_larga_completada()
                else:
                    # La soltó antes de tiempo: queda cortada (deja de sumar puntos pero NO pierde el combo)
                    nota.completada = False
                    self.ultimo_mensaje = "NOTA LARGA CORTADA"

    def actualizar(self, musica_reproduciendo: bool = True) -> dict: # es lo que llamamos en main 60 veces por segundo, avanza el tiempo interno de la cancion, avisa al main cuando empezar, si el jugador fallo una nota por no llegar a tocarla, si sostenes una nota larga suma puntos, revisa si perdiste por llegar al 0 de la energia, o si la cancion termino
        """
        Actualiza el estado de la partida en cada fotograma según el tiempo real transcurrido.
        Devuelve un diccionario indicando si debe iniciarse la música en ese instante.
        """
        eventos_motor = {"iniciar_musica": False}

        if self.estado in (self.ESTADO_PAUSADO, self.ESTADO_TERMINADO):
            return eventos_motor

        # Actualización del reloj sincronizado
        self.ultimo_tiempo_cancion = self.tiempo_cancion
        self.tiempo_cancion = self.tiempo_actual()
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
                self.ultimo_feedback_carril[nota.carril] = "FALLADA"
                self.ultimo_mensaje = "FALLADA"

        # Actualizar notas largas activas que se están manteniendo presionadas
        hay_nota_larga_activa = False
        for nota in self.notas:
            if nota.manteniendo and not nota.larga_finalizada:
                if self.tiempo_cancion >= nota.tiempo_fin:
                    # Llegó al final de la nota sin soltarla: suma la fracción restante y se completa
                    tiempo_util = max(0.0, nota.tiempo_fin - self.ultimo_tiempo_cancion)
                    self.puntuacion.puntos_nota_larga(tiempo_util)
                    nota.manteniendo = False
                    nota.larga_finalizada = True
                    nota.completada = True
                    self.puntuacion.registrar_larga_completada()
                elif self.teclas_presionadas[nota.carril]:
                    # Sigue manteniendo la tecla: suma 100 pts/s * multiplicador
                    self.puntuacion.puntos_nota_larga(dt)
                    hay_nota_larga_activa = True
                else:
                    # Respaldo por si se perdió el evento KEYUP
                    self.evaluar_liberacion_tecla(nota.carril)

        # Comprobar derrota si la energía llegó a 0
        if self.puntuacion.derrotado():
            self.finalizar_partida(ganada=False)
            return eventos_motor

        # Comprobar victoria / finalización normal de la canción
        todas_juzgadas = all(nota.juzgada for nota in self.notas)
        if todas_juzgadas and not hay_nota_larga_activa and self.estado == self.ESTADO_JUGANDO:
            tiempo_ultima_nota = self.notas[-1].tiempo_fin if self.notas else 0.0
            paso_margen_final = self.tiempo_cancion >= (tiempo_ultima_nota + self.MARGEN_FIN_CANCION)
            termino_audio = (
                (self.duracion_cancion > 0.0 and self.tiempo_cancion >= self.duracion_cancion)
                or (self.musica_iniciada and not musica_reproduciendo)
            )
            if termino_audio or paso_margen_final:
                self.finalizar_partida(ganada=True)

        return eventos_motor

    def finalizar_partida(self, ganada: bool) -> None: # invoca al GestorPuntajes
        """Cierra la partida, calcula las estadísticas finales y guarda el puntaje en puntajes.csv si no se perdió."""
        self.estado = self.ESTADO_TERMINADO
        self.ganada = ganada

        puntaje_final = self.puntuacion.puntaje_entero()
        precision = self.puntuacion.calcular_precision()
        estrellas = self.puntuacion.estrellas(ganada)
        nuevo_record = ganada and (puntaje_final > self.record_anterior)

        if ganada: # arma la data
            self.gestor_puntajes.guardar_partida(
                ruta_cancion=self.ruta_cancion,
                dificultad=self.dificultad,
                puntaje=puntaje_final,
                precision=precision,
            )

        self.resultados_finales = {
            "ganada": ganada,
            "perdio": not ganada,
            "puntaje": puntaje_final,
            "precision": precision * 100.0,  # En porcentaje (0 a 100) como espera Resultados
            "estrellas": estrellas,
            "perfectos": self.puntuacion.perfectos,
            "bien": self.puntuacion.buenos,
            "falladas": self.puntuacion.falladas,
            "falsas": self.puntuacion.notas_falsas,
            "largas_completadas": self.puntuacion.largas_completadas,
            "largas_totales": self.largas_totales,
            "combo_maximo": self.puntuacion.combo_maximo,
            "nuevo_record": nuevo_record,
            "record_anterior": self.record_anterior,
        } # guarda la data

    def obtener_notas_visibles(self, interfaz) -> list[tuple]: # esto es lo que hace que falle las notas largas!!! solamente devuelve la posicion inicial de las notas, entonces no sabe donde terminarla aunque tenga un final calculado
        """
        Calcula la posición vertical 'y' de cada nota visible según el tiempo transcurrido
        y devuelve la lista de tuplas (carril, y) en el formato que espera Interfaz.
        """
        visibles = []
        for nota in self.notas:
            # No dibujar notas cortas ya acertadas ni notas largas ya finalizadas
            if nota.juzgada and nota.resultado in ("perfecto", "bien") and not nota.es_larga():
                continue
            if nota.es_larga() and nota.larga_finalizada:
                continue

            progreso = 1.0 - (nota.tiempo - self.tiempo_cancion) / self.TIEMPO_CAIDA
            y = interfaz.y_arriba + progreso * (interfaz.y_golpe - interfaz.y_arriba)
             # LO QUE TENGO QUE AGREGAR SI QUIERO QUE VEA LAS NOTAS LARGAS:
            if nota.es_larga():
                progreso_fin = 1.0 - (nota.tiempo_fin - self.tiempo_cancion) / self.TIEMPO_CAIDA
                y_fin = interfaz.y_arriba + progreso_fin * (interfaz.y_golpe - interfaz.y_arriba)
            else:
                y_fin = y  # Si es corta, la cola coincide con la cabeza"""
            if interfaz.y_arriba <= y <= interfaz.y_abajo:
                # con lo que gregue arriba, aca tendria que meter que:
                visibles.append((nota.carril, y, y_fin))
                # en lugar de visibles.append((nota.carril, y))
            
        return visibles 
