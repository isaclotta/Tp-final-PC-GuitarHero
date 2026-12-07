"""
Contenedor y Controlador Visual del Gameplay
¿Qué hace?: Actúa como el controlador intermedia entre la lógica pura de jugabilidad.py 
y el renderizador de interfaz.py.
¿Cómo funciona?:
Gestiona la cuenta regresiva inicial (3, 2, 1) antes de arrancar la música.
Escucha la tecla ESC durante el juego para disparar el menú de pausa.
Recibe el diccionario de datos enviado desde main.py y se lo pasa a la interfaz para que 
dibuje las notas y la pista.
Entradas / Salidas: Recibe los eventos de teclado y el estado actual de la partida. No 
devuelve datos directos, modifica banderas de pausa/salida.
Interacción: Coordina directamente las llamadas entre main.py, jugabilidad.py e 
interfaz.py.
💡 Clave para la defensa: Aísla el bucle gráfico de la partida y administra el estado 
transitorio del 3, 2, 1.
"""
import pygame
from colores import AMARILLO #muestro los numeros de la cuenta regresiva

class Partida:
    """muestra la cuenta regresiva y la interfaz del juego que ya hice anteriormente."""
    def __init__(self, fondo, interfaz) -> None:
        """guarda la interfaz y prepara la cuenta regresiva."""
        self.fondo = fondo
        self.interfaz = interfaz
        self.cuenta_regresiva = 3.0 # asi queda tipo 3, 2, 1 
        self.lista_para_empezar = False #cuando este en true empieza la cancion 
        self.pedir_pausa = False
        self.fuente = pygame.font.Font(None, 130)
        self.datos: dict = {}
    def manejar_evento(self, evento: pygame.event.Event) -> None:
        """solicita pausar la partida cuando se presiona ESC."""
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE:
                self.pedir_pausa = True
    def actualizar(self, dt: float) -> None:
        """descuenta el tiempo de la cuenta regresiva."""
        if self.cuenta_regresiva > 0:
            self.cuenta_regresiva = max(0.0, self.cuenta_regresiva - dt) #se resta el tiempo regresivo 
            if self.cuenta_regresiva == 0: #si termino la cuenta regresiva... esta listo para empezar 
                self.lista_para_empezar = True
    def recibir_datos(self, notas: list, puntaje: int, combo: int, multiplicador: int, teclas: list, energia: float, cancion: str, dificultad: str,
                      record: int, tiempo_restante: str) -> None:
        """guarda los datos que recibe de la lógica del juego."""
        mensaje = ""
        self.datos = {"notas": notas, "puntaje": puntaje, "combo": combo, "multiplicador": multiplicador, "teclas": teclas,
                      "energia": energia, "cancion": cancion, "dificultad": dificultad, "record": record, "tiempo_restante": tiempo_restante, "mensaje": mensaje}
    def dibujar(self, ventana) -> None:
        """Dibuja la cuenta regresiva o la interfaz de la partida."""
        if self.cuenta_regresiva > 0: #si seguimos en cuenta regresiva...
            ventana.blit(self.fondo, (0, 0))
            numero = str(int(self.cuenta_regresiva) + 1) #asi muestra, 3,2,1 
            texto = self.fuente.render(numero, True, AMARILLO)
            ventana.blit(texto, texto.get_rect(center=(600, 325)))
        elif len(self.datos) > 0:
            self.interfaz.dibujar(ventana, self.datos["notas"], self.datos["puntaje"], self.datos["combo"], self.datos["multiplicador"],
                                  self.datos["teclas"], self.datos["energia"], self.datos["cancion"], self.datos["dificultad"], self.datos["record"],
                                  self.datos["tiempo_restante"], self.datos["mensaje"])
        else:
            ventana.blit(self.fondo, (0, 0))


