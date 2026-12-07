# idea general:
# las notas que caen en tiempos fuertes del compas (los beats principales)
# son mas importantes que las notas a destiempo
# al bajar la dficultad, se prioriza esos mas cercano a los beats

MILISEGUNDOS_POR_SEGUNDO = 1000
CANTIDAD_CARRILES_EXPERTO = 5

# Tabla de importancia. Cada fila es (importancia, lugares de referencia);
# cada lugar de referencia es una fracción (numerador, denominador).
# Las filas se revisan en este orden y se usa la primera que se cumple.
TABLA_IMPORTANCIA = [
    (0, [(0, 1), (1, 1)]),
    (1, [(1, 2)]),
    (2, [(1, 3), (2, 3)]),
    (3, [(1, 4), (3, 4)]),
] # esto define la jerarquia
IMPORTANCIA_MAXIMA = 4


TOLERANCIA_NUMERADOR = 6
TOLERANCIA_DENOMINADOR = 100


MARGEN_MS = 10

FRACCION_RESPIRO = (1, 2)          
CADA_CUANTOS_GOLPES_RESPIRO = 8    

TRADUCCION_DIFICIL = (0, 1, 2, 3, 4)
TRADUCCIONES_MEDIO = [
    (0, 1, 2, 3, 3),
    (0, 1, 2, 2, 3),
    (0, 1, 1, 2, 3),
    (0, 0, 1, 2, 3),
]
TRADUCCIONES_FACIL = [
    (0, 1, 2, 2, 2),
    (0, 1, 1, 2, 2),
    (0, 1, 1, 1, 2),
    (0, 0, 1, 2, 2),
    (0, 0, 1, 1, 2),
    (0, 0, 0, 1, 2),
]


ORDEN_DIFICULTADES = ["dificil", "medio", "facil"]
PARAMETROS = {
    "dificil": {
        "S": (1, 4),
        "max_carriles": 2,
        "H": (1, 4),
        "traducciones": [TRADUCCION_DIFICIL],
        "respiro": True,
    },
    "medio": {
        "S": (1, 2),
        "max_carriles": 2,
        "H": (1, 2),
        "traducciones": TRADUCCIONES_MEDIO,
        "respiro": False,
    },
    "facil": {
        "S": (1, 1),
        "max_carriles": 1,
        "H": (1, 4),
        "traducciones": TRADUCCIONES_FACIL,
        "respiro": False,
    },
}



def a_milisegundos(segundos):
    """
    Convierte un tiempo no negativo en segundos a milisegundos enteros.
    para evitar la impresicion de las computadoras al sumar numeros float
    """
    return int((segundos * MILISEGUNDOS_POR_SEGUNDO + 0.5) // 1)


def a_segundos(milisegundos):
    """Convierte milisegundos enteros a segundos (float)."""
    return milisegundos / MILISEGUNDOS_POR_SEGUNDO


def redondear_division(numerador, denominador):
    """Divide dos enteros no negativos (denominador > 0) y redondea al
    entero más cercano; si queda justo en la mitad, redondea hacia arriba.

    Equivale a sumar 1/2 al cociente y truncar con //.
    """
    return (2 * numerador + denominador) // (2 * denominador)



def validar_entrada(beats, notas_experto):
    """
    Verifica los supuestos básicos de la entrada (en segundos).

    beats: Tienen que ser al menos 2 valores estrictamente crecientes y no negativos.
    notas_experto: tuplas (tiempo, carril, duracion) ordenadas por tiempo, con tiempo y duracion no negativos asi como carril entero entre 0 y 4.

    Si se cumplen todas las condiciones no hace nada, mientras que en el caso contrario lanza ValueError con un mensaje descriptivo del error.
    """
    if len(beats) < 2:
        raise ValueError("Se necesitan al menos dos beats.")
    if beats[0] < 0:
        raise ValueError("Los beats no pueden ser negativos.")
    for posicion in range(1, len(beats)):
        if not beats[posicion - 1] < beats[posicion]:
            raise ValueError(f"Los beats no crecen en la posición {posicion}.")

    for posicion, nota in enumerate(notas_experto):
        if len(nota) != 3:
            raise ValueError(f"La nota {posicion} no es (tiempo, carril, duracion).")
        tiempo, carril, duracion = nota
        if tiempo < 0:
            raise ValueError(f"La nota {posicion} tiene un tiempo negativo.")
        # carril % 1 != 0 indica que el carril tiene parte decimal.
        if carril % 1 != 0 or carril < 0 or carril >= CANTIDAD_CARRILES_EXPERTO:
            raise ValueError(f"La nota {posicion} tiene un carril inválido: {carril}.")
        if duracion < 0:
            raise ValueError(f"La nota {posicion} tiene una duración negativa.")
        if posicion > 0 and tiempo < notas_experto[posicion - 1][0]:
            raise ValueError(f"La nota {posicion} no está ordenada por tiempo.")


def convertir_beats(beats):
    """Devuelve una lista nueva con los beats en milisegundos."""
    beats_ms = []
    for beat in beats:
        beats_ms.append(a_milisegundos(beat))
    return beats_ms


def convertir_notas(notas): # usa la funcion a milisegundos
    """Devuelve una lista nueva de tuplas (tiempo_ms, carril, duracion_ms)."""
    notas_ms = []
    for tiempo, carril, duracion in notas:
        notas_ms.append((a_milisegundos(tiempo), int(carril),
                         a_milisegundos(duracion)))
    return notas_ms


def agrupar_golpes(notas):
    """Agrupa en golpes las notas que están en el mismo instante.

    Entrada: lista de tuplas (tiempo_ms, carril, duracion_ms) ordenada por
    tiempo.
    Salida: lista de tuplas (tiempo_ms, carriles, duracion_ms), una por
    golpe y en el mismo orden, donde carriles es la lista ordenada (sin
    repetir) de los carriles de esas notas y duracion_ms es la mayor de sus
    duraciones.
    """
    golpes = []
    carriles = []
    tiempo_actual = None
    duracion_maxima = 0
    for tiempo, carril, duracion in notas:
        if tiempo != tiempo_actual:
            # Empieza un golpe nuevo: se guarda el anterior, si había.
            if tiempo_actual is not None:
                carriles.sort()
                golpes.append((tiempo_actual, carriles, duracion_maxima))
            tiempo_actual = tiempo
            carriles = []
            duracion_maxima = duracion
        if carril not in carriles:
            carriles.append(carril)
        duracion_maxima = max(duracion_maxima, duracion)
    if tiempo_actual is not None:
        carriles.sort()
        golpes.append((tiempo_actual, carriles, duracion_maxima))
    return golpes


def buscar_ultimo_beat_menor_o_igual(tiempo, beats):
    """Búsqueda binaria de la posición del último beat menor o igual que
    tiempo.

    Precondición: beats ordenada y beats[0] <= tiempo. Cada vuelta descarta
    la mitad de la lista que no puede contener la respuesta.
    """
    izquierda = 0
    derecha = len(beats) - 1
    encontrado = 0
    while izquierda <= derecha:
        medio = (izquierda + derecha) // 2
        if beats[medio] <= tiempo:
            encontrado = medio      # sirve, pero puede haber otro más a la derecha
            izquierda = medio + 1
        else:
            derecha = medio - 1
    return encontrado


def calcular_beat(tiempo, beats):
    """Determina el beat de un golpe y la duración de este.

    El beat del golpe es el último beat menor o igual que su tiempo, y d es
    el tiempo del beat siguiente menos el de ese beat. Casos especiales de
    la consigna:
      * si el golpe está antes del primer beat, se usa el primer beat;
      * si está en el último beat o después, se usa el anteúltimo beat.

    Entrada: tiempo y beats en milisegundos (al menos dos beats).
    Salida: tupla (inicio_del_beat, d), en milisegundos.
    """
    if tiempo < beats[0]:
        posicion = 0
    elif tiempo >= beats[-1]:
        posicion = len(beats) - 2
    else:
        posicion = buscar_ultimo_beat_menor_o_igual(tiempo, beats)
    inicio = beats[posicion]
    return inicio, beats[posicion + 1] - inicio


def esta_cerca(desplazamiento, d, referencia):
    """Indica si el lugar (desplazamiento / d) está a menos de 0.06 del
    lugar de referencia (numerador / denominador).

    Se quiere |desplazamiento / d - num / den| < 6 / 100. Multiplicando
    todo por 100 * den * d (positivo) queda una comparación entre enteros:
        |100 * den * desplazamiento - 100 * num * d| < 6 * den * d
    La comparación es estricta, como en la consigna.
    """
    numerador, denominador = referencia
    lugar_escalado = TOLERANCIA_DENOMINADOR * denominador * desplazamiento
    referencia_escalada = TOLERANCIA_DENOMINADOR * numerador * d
    tolerancia_escalada = TOLERANCIA_NUMERADOR * denominador * d
    return abs(lugar_escalado - referencia_escalada) < tolerancia_escalada


def importancia_de_lugar(desplazamiento, d):
    """Clasifica el lugar de un golpe con la tabla de importancia.

    Entrada: desplazamiento del golpe desde su beat y duración d del beat,
    en milisegundos (el lugar es desplazamiento / d).
    Salida: importancia de 0 a 4. Las filas se revisan en orden y se usa la
    primera que se cumple; por eso, si un lugar está cerca de 1/3 y de 1/4 a
    la vez (como 0.29), su importancia es 2.
    """
    for importancia, referencias in TABLA_IMPORTANCIA:
        for referencia in referencias:
            if esta_cerca(desplazamiento, d, referencia):
                return importancia
    return IMPORTANCIA_MAXIMA


def calcular_importancia(tiempo, beats):
    """Calcula la importancia (0 a 4) de un golpe.

    Si el golpe está antes del primer beat, o en el último beat o después,
    su importancia es 4 sin calcular el lugar. Si no, se usa la tabla.
    Tiempo y beats en milisegundos.
    """
    if tiempo < beats[0] or tiempo >= beats[-1]:
        return IMPORTANCIA_MAXIMA
    inicio, d = calcular_beat(tiempo, beats)
    return importancia_de_lugar(tiempo - inicio, d)


def construir_golpes(beats, notas):
    """Arma los golpes del experto con todos los datos que usan los pasos.

    Entrada: beats en milisegundos y notas (tiempo_ms, carril, duracion_ms)
    ordenadas por tiempo.
    Salida: lista de golpes (diccionarios) ordenada por tiempo.
    """
    golpes = []
    for tiempo, carriles, duracion in agrupar_golpes(notas):
        inicio, d = calcular_beat(tiempo, beats)
        golpe = {
            "tiempo": tiempo,
            "carriles": carriles,
            "duracion": duracion,
            "d": d,
            "importancia": calcular_importancia(tiempo, beats),
        }
        golpes.append(golpe)
    return golpes



def esta_a_distancia_minima(distancia, d, S):
    """Indica si distancia >= S * d - 0.01 s (todo en milisegundos).

    Con S = num / den, multiplicando por den (positivo):
        den * distancia >= num * d - 10 * den
    """
    numerador, denominador = S
    return denominador * distancia >= numerador * d - MARGEN_MS * denominador


def orden_por_importancia(golpes):
    """Devuelve las posiciones de los golpes ordenadas por importancia (de 0
    a 4) y, a igual importancia, por tiempo.
    """
    orden = []
    for importancia in range(IMPORTANCIA_MAXIMA + 1):
        for posicion, golpe in enumerate(golpes):
            if golpe["importancia"] == importancia:
                orden.append(posicion)
    return orden


def respeta_separacion(golpes, aceptados, posicion, S):
    """
    Indica si el golpe en esa posición está a distancia mínima o más de
    TODOS los golpes ya aceptados.
    """
    candidato = golpes[posicion]

    vecino = posicion - 1
    while vecino >= 0:
        distancia = candidato["tiempo"] - golpes[vecino]["tiempo"]
        if esta_a_distancia_minima(distancia, candidato["d"], S):
            break
        if aceptados[vecino]:
            return False
        vecino -= 1

    vecino = posicion + 1
    while vecino < len(golpes):
        distancia = golpes[vecino]["tiempo"] - candidato["tiempo"]
        if esta_a_distancia_minima(distancia, candidato["d"], S):
            break
        if aceptados[vecino]:
            return False
        vecino += 1

    return True


def filtrar_separacion(golpes, S): # elimina las notas muy juntas
    """Paso 1: deja solo golpes separados por al menos S x d - 0.01 s.

    Recorre los golpes por importancia (y, a igual importancia, por tiempo)
    y acepta cada uno si está a esa distancia o más de todos los ya
    aceptados.
    """
    aceptados = []
    for golpe in golpes:
        aceptados.append(False)

    for posicion in orden_por_importancia(golpes):
        if respeta_separacion(golpes, aceptados, posicion, S):
            aceptados[posicion] = True

    # Se recorre la lista original para devolverlos ordenados por tiempo.
    resultado = []
    for posicion, golpe in enumerate(golpes):
        if aceptados[posicion]:
            resultado.append(golpe)
    return resultado



def sigue_la_corrida(anterior, siguiente, fraccion):
    """Indica si el golpe siguiente continúa la corrida del anterior.

    Lo hace si la distancia entre ambos es fraccion x d, con un margen de
    0.01 s para arriba o para abajo (bordes incluidos), donde d es la del
    golpe anterior. Con fraccion = num / den, multiplicando por den:
        |den * distancia - num * d| <= 10 * den
    """
    numerador, denominador = fraccion
    distancia = siguiente["tiempo"] - anterior["tiempo"]
    diferencia = denominador * distancia - numerador * anterior["d"]
    return abs(diferencia) <= MARGEN_MS * denominador


def dividir_en_corridas(golpes, fraccion):
    """Divide una lista de golpes ordenada por tiempo en corridas.

    Una corrida es una secuencia de golpes consecutivos en la que cada uno
    sigue la corrida del anterior; un golpe aislado es una corrida de 1.

    Salida: lista de listas de golpes, en orden.
    """
    corridas = []
    for golpe in golpes:
        if len(corridas) > 0 and sigue_la_corrida(corridas[-1][-1], golpe,
                                                  fraccion):
            corridas[-1].append(golpe)
        else:
            corridas.append([golpe])
    return corridas


def es_acorde_o_nota_larga(golpe):
    """Indica si el golpe es acorde (más de un carril) o nota larga
    (duración mayor que 0), según sus datos del experto."""
    return len(golpe["carriles"]) > 1 or golpe["duracion"] > 0


def sumar_importancias(golpes):
    """Suma de las importancias de una lista de golpes."""
    suma = 0
    for golpe in golpes:
        suma += golpe["importancia"]
    return suma


def contar_acordes_o_largas(golpes):
    """Cantidad de golpes que son acorde o nota larga."""
    cantidad = 0
    for golpe in golpes:
        if es_acorde_o_nota_larga(golpe):
            cantidad += 1
    return cantidad


def elegir_alternativa(corrida):
    """
    Elige qué golpes de una corrida de 3 o más golpes se conservan.
    """
    opcion_a = corrida[0::2]
    opcion_b = corrida[1::2]

    promedio_a = sumar_importancias(opcion_a) * len(opcion_b)
    promedio_b = sumar_importancias(opcion_b) * len(opcion_a)
    if promedio_a < promedio_b:
        return opcion_a
    if promedio_b < promedio_a:
        return opcion_b

    proporcion_a = contar_acordes_o_largas(opcion_a) * len(opcion_b)
    proporcion_b = contar_acordes_o_largas(opcion_b) * len(opcion_a)
    if proporcion_a > proporcion_b:
        return opcion_a
    if proporcion_b > proporcion_a:
        return opcion_b

    return opcion_a


def filtrar_corridas(golpes, S):
    """En corridas a distancia S x d, deja uno sí y uno no.

    Las corridas de 1 o 2 golpes quedan como están; en las de 3 o más se
    usa elegir_alternativa.

    Entrada: lista de golpes ordenada por tiempo y S (fracción de beat).
    Salida: lista nueva de golpes, ordenada por tiempo.
    """
    resultado = []
    for corrida in dividir_en_corridas(golpes, S):
        if len(corrida) <= 2:
            resultado.extend(corrida)
        else:
            resultado.extend(elegir_alternativa(corrida))
    return resultado


def aplicar_respiro(golpes):
    """
    (solo difícil) en cada corrida a 1/2 beat saca el octavo, el dieciseisavo, el venticuatroavo... golpe, esto para que nunca queden mas de 7 seguidos.

    Entrada: lista de golpes ordenada por tiempo.
    Salida: lista nueva de golpes, ordenada por tiempo.
    """
    resultado = []
    for corrida in dividir_en_corridas(golpes, FRACCION_RESPIRO):
        for numero, golpe in enumerate(corrida, 1):
            if numero % CADA_CUANTOS_GOLPES_RESPIRO != 0:
                resultado.append(golpe)
    return resultado


def seleccionar_golpes(golpes, S, con_respiro):
    """Etapa de selección de una dificultad (pasos 1, 2 y, si corresponde,
    3) a partir de los golpes de la dificultad anterior.

    Salida: sublista nueva de los golpes recibidos, ordenada por tiempo.
    """
    seleccion = filtrar_separacion(golpes, S)
    seleccion = filtrar_corridas(seleccion, S)
    if con_respiro:
        seleccion = aplicar_respiro(seleccion)
    return seleccion


def carriles_minimos(golpes):
    """Lista con el carril más bajo de cada golpe, en orden."""
    minimos = []
    for golpe in golpes:
        minimos.append(min(golpe["carriles"]))
    return minimos


def contar_cambios_perdidos(minimos, traduccion):
    """Cuenta los cambios de carril que pierde una traducción.

    Un cambio de carril es un par de golpes consecutivos cuyos carriles más
    bajos son distintos; se pierde si la traducción manda esos dos carriles
    al mismo carril.
    """
    perdidos = 0
    for posicion in range(1, len(minimos)):
        anterior = minimos[posicion - 1]
        actual = minimos[posicion]
        if anterior != actual and traduccion[anterior] == traduccion[actual]:
            perdidos += 1
    return perdidos


def es_mas_grande(traduccion, otra):
    """Indica si traduccion es más grande que otra, comparándolas número
    por número de izquierda a derecha (el primer número distinto decide)."""
    for posicion, carril in enumerate(traduccion):
        if carril > otra[posicion]:
            return True
        if carril < otra[posicion]:
            return False
    return False


def elegir_traduccion(golpes_experto, traducciones):
    """Paso 4: elige la traducción de carriles para toda la canción.

    Se evalúa sobre TODOS los golpes del experto, no solo sobre los que
    quedaron en la dificultad. Gana la que pierde menos cambios de carril;
    si hay empate, la más grande (ver es_mas_grande).
    """
    minimos = carriles_minimos(golpes_experto)
    mejor = traducciones[0]
    menos_perdidos = contar_cambios_perdidos(minimos, mejor)
    for traduccion in traducciones:
        perdidos = contar_cambios_perdidos(minimos, traduccion)
        if perdidos < menos_perdidos:
            mejor = traduccion
            menos_perdidos = perdidos
        elif perdidos == menos_perdidos and es_mas_grande(traduccion, mejor):
            mejor = traduccion
    return mejor


def traducir_carriles(carriles, traduccion): # la reduccion de los carriles como tal
    """
    Traduce los carriles originales del experto de un golpe.

    Si dos carriles caen en el mismo, queda uno solo (no puede haber dos
    notas con el mismo tiempo y carril).

    Salida: lista ordenada de carriles traducidos, sin repetir.
    """
    traducidos = []
    for carril in carriles:
        nuevo = traduccion[carril]
        if nuevo not in traducidos:
            traducidos.append(nuevo)
    traducidos.sort()
    return traducidos


# ---------------------------------------------------------------------------
# Pasos 5 y 6: acordes y notas largas
# ---------------------------------------------------------------------------

def limitar_acorde(carriles, max_carriles):
    """
    Paso 5: limita la cantidad de carriles de un golpe.

    carriles debe estar ordenada. Con máximo 2 (difícil y medio) quedan el
    más bajo y el más alto; con máximo 1 (fácil), solo el más bajo.

    Salida: lista nueva de carriles.
    """
    if len(carriles) <= max_carriles:
        return carriles[:]
    if max_carriles == 1:
        return [carriles[0]]
    return [carriles[0], carriles[-1]]


def calcular_duracion(golpe, golpe_siguiente, H):
    """
    Paso 6: duración (en ms) de las notas de un golpe en una dificultad.

    Parte de la duración del golpe en el experto. Si hay golpe siguiente en
    esta dificultad, la duración no puede superar
        tiempo_siguiente - tiempo - H x d.
    Si la duración, recortada o no, es menor que d / 4, pasa a ser 0. Al
    final se redondea a 3 decimales, es decir, al milisegundo.

    Como H x d puede no ser un número entero de milisegundos (H = num /
    den), las cuentas se hacen en unidades de 1/den de milisegundo.

    Entrada: golpe, golpe siguiente de la misma dificultad (None si es el
    último) y H (fracción de beat).
    Salida: duración en milisegundos (int).
    """
    numerador, denominador = H
    duracion = golpe["duracion"] * denominador
    if golpe_siguiente is not None:
        separacion = golpe_siguiente["tiempo"] - golpe["tiempo"]
        maximo = separacion * denominador - numerador * golpe["d"]
        if duracion > maximo:
            duracion = maximo
    # duracion / den < d / 4  <=>  4 * duracion < den * d
    if 4 * duracion < denominador * golpe["d"]:
        return 0
    return redondear_division(duracion, denominador)


def crear_notas(golpes, traduccion, max_carriles, H):
    """
    Pasos 4 a 6: convierte los golpes de una dificultad en notas.

    Para cada golpe traduce sus carriles originales del experto, limita el
    acorde y calcula la duración, que es la misma para todas sus notas.

    Entrada: golpes ordenados por tiempo, traducción, máximo de carriles y H.
    Salida: lista de tuplas (tiempo, carril, duracion) en segundos,
    ordenada por tiempo y, a igual tiempo, por carril.
    """
    notas = []
    for posicion, golpe in enumerate(golpes):
        if posicion + 1 < len(golpes):
            siguiente = golpes[posicion + 1]
        else:
            siguiente = None
        duracion = a_segundos(calcular_duracion(golpe, siguiente, H))
        carriles = limitar_acorde(traducir_carriles(golpe["carriles"],
                                                    traduccion),
                                  max_carriles)
        for carril in carriles:
            notas.append((a_segundos(golpe["tiempo"]), carril, duracion))
    return notas




def generar_nivel(golpes_anteriores, golpes_experto, parametros):
    """
    Genera una dificultad a partir de la dificultad inmediatamente
    anterior.

    La selección parte de los golpes de la dificultad anterior; la
    traducción se elige con todos los golpes del experto; carriles y
    duraciones salen de los datos originales de cada golpe.

    Salida: tupla (golpes_seleccionados, notas).
    """
    seleccion = seleccionar_golpes(golpes_anteriores, parametros["S"],
                                   parametros["respiro"])
    traduccion = elegir_traduccion(golpes_experto, parametros["traducciones"])
    notas = crear_notas(seleccion, traduccion, parametros["max_carriles"],
                        parametros["H"])
    return seleccion, notas


def generar_dificultades(beats, notas_experto): # minimain del archivo
    """Genera los niveles difícil, medio y fácil a partir del experto.

    Entrada:
        beats: secuencia de tiempos de los beats, en segundos, estrictamente
            creciente.
        notas_experto: lista de tuplas (tiempo, carril, duracion) del nivel
            experto, en segundos, ordenadas por tiempo y con 3 decimales.

    Salida: diccionario {"dificil": [...], "medio": [...], "facil": [...]};
    cada lista contiene tuplas (tiempo, carril, duracion) en segundos,
    ordenadas por tiempo y carril.

    No modifica los argumentos. Lanza ValueError si la entrada no cumple los
    supuestos básicos.
    """
    validar_entrada(beats, notas_experto)
    beats_ms = convertir_beats(beats)
    golpes_experto = construir_golpes(beats_ms, convertir_notas(notas_experto))

    niveles = {}
    golpes_anteriores = golpes_experto
    for nombre in ORDEN_DIFICULTADES:
        seleccion, notas = generar_nivel(golpes_anteriores, golpes_experto,
                                         PARAMETROS[nombre])
        niveles[nombre] = notas
        golpes_anteriores = seleccion
    return niveles