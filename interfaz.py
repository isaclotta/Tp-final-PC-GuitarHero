# este archivo esta desacoplado de la lpgica, solo transforma listas de numeros en figurad geometricas y colores

import pygame 
# defino los colores, medio a ojo dependiendo del rgb, algunos colores los saque de la presentacion de pygame 
FONDO_ARRIBA = (25, 10, 70)
FONDO_ABAJO = (45, 10, 55)
PANEL = (18, 12, 45)
LINEA_CARRIL = (150, 130, 230) 
GRIS_SUAVE = (210, 210, 230)
BLANCO = (255, 255, 255)

VERDE = (60, 170, 60)
ROJO = (230, 70, 70)
AMARILLO = (250, 220, 50)
AZUL = (70, 160, 255)
NARANJA = (255, 150, 50)

TEXTO_OSCURO = (30, 30, 30) #color texto cuaando es claro el fondo
ENERGIA_BORDE = (190, 190, 220) #color del borde de la barra de "energia"
ENERGIA_FONDO = (60, 60, 90) # color de la barra cuando esta vacia 
PERFECTO = (90, 220, 90) # color del texto cuando es "perfecto" la jugada del usuario, quiero que haga stand out 

class Interfaz: #organizo la pantalla mediante class define la aleta de colores, y las cordenadas fijas del lienzo de cada carril (es por esto que despues cuando disminuis la dificultad, se quedan ahi fijos estaticos feuchos)
    """ dibuja la pista, las notas y la información de la partida."""
    def __init__(self):
        """ dibuja la pista, las notas y la información de la partida."""
        self.colores = [VERDE, ROJO, AMARILLO, AZUL, NARANJA] # Colores de los 5 carriles
        self.cantidad_carriles = 5
        # los fonts
        self.fuente_titulo = pygame.font.Font(None, 56)  #puse mas o menos el tamaño que quiero 
        self.fuente_grande = pygame.font.Font(None, 48) # el none es para la fuente x defecto 
        self.fuente_media = pygame.font.Font(None, 34)
        self.fuente_chica = pygame.font.Font(None, 26)
        self.fondo = pygame.image.load("imagenes/fondo.jpg").convert()
        self.fondo = pygame.transform.scale(self.fondo, (1200, 650))

# la geometria de la pista
        self.y_arriba = 80 # empieza a 80 pixeles del borde superior 
        self.y_abajo = 560 # termina a 560 píxeles del borde superior.

        self.x_izq_arriba = 250 # El borde izquierdo empieza en x = 250.
        self.x_der_arriba = 550 # El borde derecho empieza en x = 550.

        self.x_izq_abajo = 120
        self.x_der_abajo = 760 #quiero que la parte inferior sea mas ancha que la de arriba (como se ve visualmente en el juego)

        self.y_golpe = 485 # es la altura en la que tiene que "pegarle" a la tecla el usuario --> cuando la nota llega a esta posicion, se toca la tecla
  
# panel del costado
        self.panel_x = 860
        self.panel_y = 25
        self.panel_ancho = 290
        self.panel_alto = 590

    def x_izquierdo(self, y: float) -> float:
        """calcula el borde izquierdo de la pista a una altura dada."""
        proporcion = (y - self.y_arriba) / (self.y_abajo - self.y_arriba)
        return self.x_izq_arriba + (self.x_izq_abajo - self.x_izq_arriba) * proporcion # Cuando proporcion vale 0, devuelve 250, la posición superior. Cuando vale 1, devuelve 120, la posición inferior.
    
    def x_derecho(self, y: float) -> float:
        """calcula el borde derecho de la pista a una altura dada."""
        proporcion = (y - self.y_arriba) / (self.y_abajo - self.y_arriba)
        return self.x_der_arriba + (self.x_der_abajo - self.x_der_arriba) * proporcion
    
    def x_centro_carril(self, carril: int, y: float) -> float:
        """calcula el centro de uno de los cinco carriles, nos ayuda a que queden centradas las notas y los botones"""
        x_izq = self.x_izquierdo(y)
        x_der = self.x_derecho(y)
        ancho_carril = (x_der - x_izq) / 5 # cuanto mide el carril 
        return x_izq + ancho_carril * (carril + 0.5) # el 0.5 nos lleva a la mitad del carril 
    
    def dibujar_fondo(self, ventana) -> None:
        """Dibuja la imagen de fondo del videojuego."""
        ventana.blit(self.fondo, (0, 0)) #asi tenemos la imagen como fondo 
    
    def dibujar_pista(self, ventana) -> None:
        """crear la pista y su perspectiva, la linea de golpe, las divisoones verticales que separan los cariles, etc."""
        pygame.draw.line(ventana, LINEA_CARRIL, (self.x_izq_arriba, self.y_arriba), (self.x_izq_abajo, self.y_abajo), 3) #el borde izquierdo
        pygame.draw.line(ventana, LINEA_CARRIL, (self.x_der_arriba, self.y_arriba), (self.x_der_abajo, self.y_abajo), 3) #el borde derecho
        pygame.draw.line(ventana, LINEA_CARRIL, (self.x_izq_arriba, self.y_arriba), (self.x_der_arriba, self.y_arriba), 3) #borde superior 
        # las cuatro lineas para separar los 5 carriles; 
        for i in range(1, self.cantidad_carriles):
           x1 = self.x_izq_arriba + (self.x_der_arriba - self.x_izq_arriba) * i / 5
           x2 = self.x_izq_abajo + (self.x_der_abajo - self.x_izq_abajo) * i / 5
           pygame.draw.line(ventana, LINEA_CARRIL,(int(x1), self.y_arriba), (int(x2), self.y_abajo), 1) 
        # el momento que la nota llega a los botones
        pygame.draw.line(ventana, BLANCO,(int(self.x_izquierdo(self.y_golpe)), self.y_golpe),(int(self.x_derecho(self.y_golpe)), self.y_golpe), 3)
        #ahora armo los botones. 
    
    def dibujar_botones(self, ventana, teclas: list) -> None: 
        """Dibuja los botones A-S-D-F-G y marca los que están apretados."""
        letras = ["A", "S", "D", "F", "G"] #las teclas de cada boton 
        for i in range(self.cantidad_carriles):
            x = int(self.x_centro_carril(i, self.y_golpe))
            color = self.colores[i] #buscamos el color en la lista previamente hecha "i" indica posicion 
            centro = (x, self.y_golpe) #aca es donde se va a dibujar el boton, osea la posicion donde lo vamos a dibujar 
            pygame.draw.circle(ventana, color, centro, 25, 4) #25 es radio, 4 es grosor (no es completamente relleno el circulo)
            if teclas[i]: #si esta presionada la tecla... 
                pygame.draw.circle(ventana, color, centro, 21)
                pygame.draw.circle(ventana, BLANCO, centro, 30, 3)
            letra = self.fuente_chica.render(letras[i], True, BLANCO) #render convierte el texto en una imagen
            ventana.blit(letra, letra.get_rect(center=(x, self.y_golpe + 45))) #el +45 es para colocar la letra abajo del boton 
    
    def dibujar_notas(self, ventana, notas: list) -> None: # ACA ES DONDE FALLABAN LAS NOTAS LARGAS PORQUE NO LAS DIBUJABA
        """Dibuja las notas recibidas, sin decidir si fueron acertadas."""
        for carril, y , y_fin in notas: # si lo arreglo deberia ser for carril, y, y_fin in notas (tupla de 3 elementos)
            if 0 <= carril < 5: # borré lo siguiente: and self.y_arriba <= y <= self.y_abajo: 
                #comprobamos que la nota se puede dibujar 
                color = self.colores[carril]
                if y_fin < y: # agrego el dibujo de la cola antes de que se dibujen los circulos pra que la cola quede por atras
                    y_a = min(self.y_abajo, max(self.y_arriba, y))
                    y_b = min(self.y_abajo, max(self.y_arriba, y_fin))
                    if y_a > y_b:
                        x_inicio = int(self.x_centro_carril(carril, y_a))
                        x_fin = int(self.x_centro_carril(carril, y_b))
                        pygame.draw.line(ventana, color, (x_inicio, int(y_a)), (x_fin, int(y_b)), 14)
                        pygame.draw.line(ventana, BLANCO, (x_inicio, int(y_a)), (x_fin, int(y_b)), 4)
                if self.y_arriba <= y <= self.y_abajo:
                    x = int(self.x_centro_carril(carril, y)) #posicion horizontal de nota, asi queda centrada
                    proporcion = (y - self.y_arriba) / (self.y_abajo - self.y_arriba)
                    radio = int(10 + 14 * proporcion) 
                    # calcula cuánto avanzó la nota desde la parte superior hasta la inferior de la pista, y calcula su radio.
                    pygame.draw.circle(ventana, self.colores[carril], (x, int(y)), radio)
                    pygame.draw.circle(ventana, BLANCO, (x, int(y)), radio, 2) #para resaltar 
             
    def dibujar_panel(self, ventana, cancion: str, dificultad: str, puntaje: int, record: int, combo: int, energia: float, multiplicador: int, tiempo_restante: str) -> None:
        """Muestra la canción, dificultad, puntaje, récord, combo, energía y tiempo."""
        pygame.draw.rect(ventana, PANEL,(self.panel_x, self.panel_y, self.panel_ancho, self.panel_alto))
        pygame.draw.rect(ventana, LINEA_CARRIL, (self.panel_x, self.panel_y, self.panel_ancho, self.panel_alto), 2) #misma posicion pero solo el borde (por cuestiones esteticas)
       
        # titulo de cancion y dificultad 
        texto_cancion = self.fuente_grande.render(cancion, True, BLANCO)
        ventana.blit(texto_cancion, texto_cancion.get_rect(center=(self.panel_x + 145, 65))) #145 es la mitad de 290 que es lo que mide el panel, 65 es la altura
        
        pygame.draw.rect(ventana, ROJO, (self.panel_x + 90, 85, 110, 32)) #aca la dificultad, rectangulo rojo donde se ve
        texto_dific = self.fuente_chica.render(dificultad, True, TEXTO_OSCURO)  # el texto de dificultad
        ventana.blit(texto_dific, texto_dific.get_rect(center=(self.panel_x + 145, 101))) # coloca el texto en el rectangulo 
       
        # la parte del puntaje y record 
        texto_puntaje = self.fuente_chica.render("PUNTAJE", True, GRIS_SUAVE)
        ventana.blit(texto_puntaje, texto_puntaje.get_rect(center=(self.panel_x + 145, 165)))

        texto_puntos = self.fuente_titulo.render(str(puntaje), True, BLANCO) #str porque el render es con cadenas 
        ventana.blit(texto_puntos, texto_puntos.get_rect(center=(self.panel_x + 145, 205))) 

        texto_record = self.fuente_chica.render(f"Récord: {record}", True, GRIS_SUAVE)
        ventana.blit(texto_record, texto_record.get_rect(center=(self.panel_x + 145, 245)))

        texto_combo = self.fuente_media.render(f"COMBO: {combo}", True, BLANCO) #texto del combo con el valor recibido 
        ventana.blit(texto_combo, texto_combo.get_rect(center=(self.panel_x + 145, 330)))

        texto_multi = self.fuente_chica.render(f"MULTIPLICADOR: x{multiplicador}", True, AMARILLO)
        ventana.blit(texto_multi, texto_multi.get_rect(center=(self.panel_x + 145, 355)))

        #ahora para la barra de energia
        texto = self.fuente_media.render("ENERGÍA", True, BLANCO)
        ventana.blit(texto, texto.get_rect(center=(self.panel_x + 145, 390)))
        barra_x = self.panel_x + 45 #donde empieza horizontalmente la barra
        barra_y = 425 #posicion vertical 
        barra_ancho = 200 #el ancho de la barra 
        barra_alto = 24 #altura de la barra 
        pygame.draw.rect(ventana, ENERGIA_FONDO,(barra_x, barra_y, barra_ancho, barra_alto))

        #color segun energia: 
        if energia < 35:
            color_energia = ROJO
        elif energia < 70:
            color_energia = AMARILLO
        else:
            color_energia = VERDE
        energia_visible = max(0, min(100, energia))# tiene que ser entre 0 y 100
        ancho_lleno = int(barra_ancho * energia_visible / 100) #calculo de cuantos pixeles debe ocupar la parte llena 
        pygame.draw.rect(ventana, color_energia, (barra_x, barra_y, ancho_lleno, barra_alto)) #dibujo de la energia 
        pygame.draw.rect(ventana, ENERGIA_BORDE, (barra_x, barra_y, barra_ancho, barra_alto), 2) #borde de la energia 
        #tiempo de cancion 
        texto = self.fuente_media.render(f"tiempo restante : {tiempo_restante}", True, BLANCO)
        ventana.blit(texto, texto.get_rect(center=(self.panel_x + 145, 560)))

    # junto todos los dibujos en una sola funcion, el mini-main de este archivo
    def dibujar(self, ventana, notas: list, puntaje: int, combo: int, multiplicador: int, teclas: list, energia: float, cancion: str, dificultad: str, record: int,
                tiempo_restante: str, mensaje: str = "") -> None:
        """Dibuja todos los elementos visuales de la partida con los datos recibidos"""
        #llamo a todas las funciones 
# los carriles 
        if dificultad == "FACIL":
            self.cantidad_carriles = 3
        elif dificultad == "MEDIO":
            self.cantidad_carriles = 4
        else:
            self.cantidad_carriles = 5

        self.dibujar_fondo(ventana)
        self.dibujar_pista(ventana)
        self.dibujar_notas(ventana, notas)
        self.dibujar_botones(ventana, teclas)
        self.dibujar_panel(ventana, cancion, dificultad, puntaje, record, combo, energia, multiplicador, tiempo_restante)

        if mensaje != "":
            if mensaje == "PERFECTO":
                color_mensaje = VERDE
            elif mensaje == "BIEN":
                color_mensaje = AMARILLO
            elif mensaje == "FALLADA":
                color_mensaje = ROJO
            elif mensaje == "NOTA FALSA":
                color_mensaje = NARANJA
            elif mensaje == "NOTA LARGA CORTADA":
                color_mensaje = ROJO
            else:
                color_mensaje = BLANCO

            texto = self.fuente_media.render(mensaje, True, color_mensaje)
            ventana.blit(texto, texto.get_rect(center=(440, 340)))