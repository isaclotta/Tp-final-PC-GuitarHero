Para el trabajo práctico final de Pensamiento Computacional hicimos una versión de Guitar Hero utilizando Python y Pygame. 
La idea del juego es que el usuario pueda elegir una canción y una dificultad, y 
después tocar las notas que van apareciendo en la pantalla usando el teclado.
El objetivo es acertar la mayor cantidad de notas posible para conseguir puntos, mantener el combo y evitar quedarse sin energía.

El programa está dividido en distintas pantallas:
Menú principal: permite elegir una canción entre las que están disponibles, organizadas por género.
Selección de dificultad: se puede elegir entre fácil, medio, difícil y experto.
Generación: si una canción todavía no tiene un nivel creado, se utiliza Autochart para generar las notas automáticamente.
Partida: después de una cuenta regresiva de tres segundos, empieza la música y aparecen las notas. Se utilizan las teclas A, S, D, F y G para jugar.
Pausa: permite detener la partida, continuar jugando o volver al menú.
Resultados: muestra el puntaje final, la precisión, las estrellas y otras estadísticas de la partida.

ERRORES arreglados: 
- MENU.PY LINEA 85 aprox (que se rompa el codigo si bajas mas de 4 lugares)
- JUGABILIDAD.PY LINEA 333 aprox (que no anden las notas largas porque no se usa el dato calculado de cuando termina cada una)
- INTERFAZ.PY LINEA 97 a 107 (como no existian los dato, no podia recibirlos y no podia hacer nada con eso, ahora los recibe, y los usa, y dibuja una franja sosten)