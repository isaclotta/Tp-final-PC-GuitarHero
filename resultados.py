"""
Pantalla de Resumen Final y Estadísticas
¿Qué hace?: Dibuja el reporte detallado al terminar una canción o al perder por falta 
de energía.
¿Cómo funciona?:
Recibe un diccionario completo con las estadísticas calculadas en puntuacion.py.
Renderiza en pantalla: Puntaje final, Precisión en %, Estrellas obtenidas (0 a 5), 
Perfectos, Buenas, Falladas, Notas falsas, Notas largas completadas/totales y Combo 
máximo.
Si el puntaje superó el récord anterior, dibuja el aviso centrado "¡NUEVO RÉCORD!".
Entradas / Salidas: Recibe el diccionario resultados_finales. 
Devuelve self.volver = True al presionar ENTER o ESC.
Interacción: Invocada por main.py inmediatamente después de que finaliza una partida.
💡 Clave para la defensa: Es una pantalla de solo lectura que cumple con la entrega de 
todas las métricas de rendimiento exigidas.
"""
import pygame
from colores import BLANCO, AMARILLO, VIOLETA, PANEL, GRIS

class Resultados:
    """muestra las estadísticas finales que calcula la lógica del juego."""

    def __init__(self, fondo, puntaje: int, precision: float, estrellas: int, perfectos: int, bien: int, falladas: int,
                 falsas: int, largas_completadas: int, largas_totales: int, combo_maximo: int, nuevo_record: bool, perdio: bool) -> None:
        """guarda las estadísticas recibidas y prepara los fonts."""
        self.fondo = fondo
        self.puntaje = puntaje
        self.precision = precision
        self.estrellas = estrellas
        self.perfectos = perfectos
        self.bien = bien
        self.falladas = falladas
        self.falsas = falsas
        self.largas_completadas = largas_completadas
        self.largas_totales = largas_totales
        self.combo_maximo = combo_maximo
        self.nuevo_record = nuevo_record
        self.perdio = perdio
        self.volver = False
        self.fuente_titulo = pygame.font.Font(None, 65)
        self.fuente = pygame.font.Font(None, 30)
        self.fuente_chica = pygame.font.Font(None, 25)

    def manejar_evento(self, evento) -> None:
        """permite regresar al menú con Enter o ESC."""
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_RETURN or evento.key == pygame.K_ESCAPE:
                self.volver = True

    def dibujar(self, ventana: pygame.Surface) -> None:
        """Dibuja el puntaje y todas las estadísticas obligatorias."""
        ventana.blit(self.fondo, (0, 0))
        pygame.draw.rect(ventana, PANEL, (200, 35, 800, 575))
        pygame.draw.rect(ventana, VIOLETA, (200, 35, 800, 575), 3)
        if self.perdio:
            titulo = "PERDISTE"
        else:
            titulo = "RESULTADOS"
        texto = self.fuente_titulo.render(titulo, True, BLANCO)
        ventana.blit(texto, texto.get_rect(center=(600, 80)))
        filas = [f"Puntaje: {self.puntaje}", f"Precisión: {self.precision:.1f}%", f"Estrellas: {self.estrellas}", f"Perfectos: {self.perfectos}",
                 f"Bien: {self.bien}", f"Falladas: {self.falladas}", f"Notas falsas: {self.falsas}", f"Notas largas completadas: {self.largas_completadas} / {self.largas_totales}",
                 f"Combo máximo: {self.combo_maximo}"]
        for i in range(len(filas)):
            texto = self.fuente.render(filas[i], True, GRIS)
            ventana.blit(texto, (330, 127 + 42 * i)) #fila 42 pixeles mas abajo 
        if self.nuevo_record:
            aviso = self.fuente.render("¡NUEVO RÉCORD!", True, AMARILLO)
            ventana.blit(aviso, aviso.get_rect(center=(600, 525)))
        ayuda = self.fuente_chica.render("ENTER o ESC: volver al menú", True, BLANCO)
        ventana.blit(ayuda, ayuda.get_rect(center=(600, 585)))
