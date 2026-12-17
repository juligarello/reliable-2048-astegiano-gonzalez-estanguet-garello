# Assignment 2 – 2048: cobertura, mutación y generación de tests

## Objetivo

Medir la calidad de nuestros tests y mejorarla: ver qué código ejecutan (JaCoCo), comprobar si detectan errores (PIT) y compararlos con tests generados automáticamente (Randoop). La consigna pedía apuntar a **90 % de cobertura de ramas y 90 % de mutación**.

## Herramientas

### JaCoCo: mide la cobertura
Instrumenta el bytecode y registra qué partes se ejecutan al correr los tests.

- **Instrucciones:** instrucciones de bytecode ejecutadas.
- **Líneas:** líneas de código ejecutadas.
- **Ramas:** caminos de los `if` y `switch` recorridos.

En el reporte, verde es cubierto, amarillo parcialmente cubierto y rojo no ejecutado. Su límite: un test sin ningún `assert` también suma cobertura.

### PIT (Pitest): evalúa la calidad de los tests
Hace *mutation testing*: introduce pequeños errores (mutantes) en el bytecode, como cambiar `<` por `<=` o `+` por `-`, y corre los tests contra cada uno.

- **Killed:** algún test falló, así que detectó el error.
- **Survived:** los tests ejecutan ese código pero siguieron pasando.
- **No coverage:** ningún test ejecuta esa línea.

**Mutation coverage** = mutantes detectados / total. **Test strength** = mutantes detectados / mutantes cubiertos.

### Randoop: genera los tests
Genera tests JUnit armando secuencias aleatorias de llamadas. Usa el resultado de cada secuencia para construir las siguientes (*feedback-directed*).

- **Error tests:** muestran violaciones de contratos.
- **Regression tests:** registran el comportamiento actual. No prueban que sea correcto.

## Fase 1: línea base
Etiqueta: `coverage-baseline`

**JaCoCo**

| Métrica | Cobertura | Sin cubrir / total |
|---|---|---|
| Instrucciones | 76 % | 366 / 1568 |
| Ramas | 74 % | 53 / 207 |
| Líneas | — | 78 / 286 |
| Métodos | — | 8 / 42 |

**PIT**

| Métrica | Porcentaje | Cubiertos / total |
|---|---|---|
| Line coverage | 73 % | 208 / 284 |
| Mutation coverage | 65 % | 163 / 249 |
| Test strength | 82 % | 163 / 198 |

## Fase 2: mejora de nuestros tests
Etiqueta: `coverage-improvement`

| Métrica | Antes | Después |
|---|---|---|
| JaCoCo: instrucciones | 76 % | **87 %** (189 / 1568 sin cubrir) |
| JaCoCo: ramas | 74 % | **91 %** (18 / 207 sin cubrir) |
| JaCoCo: líneas sin cubrir | 78 / 286 | **47 / 286** |
| JaCoCo: métodos sin cubrir | 8 / 42 | **5 / 42** |
| PIT: line coverage | 73 % | **84 %** (239 / 284) |
| PIT: mutation coverage | 65 % | **84 %** (210 / 249) |
| PIT: test strength | 82 % | **93 %** (210 / 227) |

Superamos el objetivo en ramas (91 %). En mutación llegamos a 84 %, por debajo del 90 %.

### Cambios realizados

#### 1. Constructor de `Board`, `equals`, potencias de 2 y `canMergeWith`
[Commit f8a3268](https://github.com/juligarello/reliable-2048-astegiano-gonzalez-estanguet-garello/commit/f8a326840a720e89e3e62eec3fb9bd87431696aa)

```java
@Test
public void testPotenciaDe2() {
    assertThrows(IllegalArgumentException.class, () -> {
        Cell cell = new Cell(5);
    });
}

@Test
public void testCanMergeWith2() {
    Cell cell2 = new Cell(0);
    Cell cell3 = new Cell(0);
    assertFalse(cell2.canMergeWith(cell3));
}

@Test
public void testEquals3() {
    Cell cell1 = new Cell(2);
    assertFalse(cell1.equals("Hola"));
}
```

#### 2. `moveLeft()` y `moveRight()`
[Commit 189e645](https://github.com/juligarello/reliable-2048-astegiano-gonzalez-estanguet-garello/commit/189e645ea03933a7e6cdf555e51df02b960a2b0b)

Probamos filas que se pueden combinar, que no se combinan y movimientos que no deben cambiar el tablero. Fragmento:

```java
board2.moveLeft();
// ... se cuentan las celdas no vacías en count
assertEquals(8, board2.getScore());
assertEquals(6, count);
```

#### 3. Mutantes sobrevivientes en los movimientos
[Commit 35bb132](https://github.com/juligarello/reliable-2048-astegiano-gonzalez-estanguet-garello/commit/35bb1320af55d5d753e63e9406daea2f3887a87c)

Los tests ejecutaban el código pero no verificaban todo su resultado. Agregamos asserts sobre el valor de retorno y el puntaje:

```java
boolean moved = board1.moveUp();
assertEquals(true, moved);

assertEquals(8, board2.getScore());

boolean noMoved = board3.moveUp();
assertEquals(false, noMoved);
```

#### 4. Estados de `Board`
[Commit 13a9e06](https://github.com/juligarello/reliable-2048-astegiano-gonzalez-estanguet-garello/commit/13a9e06173196eb09bd0e5d2893bc917615eb84c)

```java
@Test
public void testisLosingBoard4() {
    Board board1 = new Board(2);
    assertFalse(board1.isLosingBoard());
    board1.setCell(0, 0, new Cell(2));
    board1.setCell(1, 0, new Cell(2));
    board1.setCell(0, 1, new Cell(4));
    board1.setCell(1, 1, new Cell(8));
    assertFalse(board1.isLosingBoard());
}
```

#### 5. `moveUp()` y `moveDown()`
[Commit c636a75](https://github.com/juligarello/reliable-2048-astegiano-gonzalez-estanguet-garello/commit/c636a752b2957814fb30f314cdab2a2a546de1c9)

```java
// Un moveUp que no debería cambiar el tablero
// (board3 y board4 se cargan con las mismas celdas)
board3.moveUp();
assertEquals(board3, board4);
```

## Fase 3: tests generados con Randoop

### El problema del no determinismo

`Board` usaba `Math.random()` para elegir dónde aparece cada ficha y si vale 2 o 4. Un test de Randoop podía registrar un resultado que no se repetía en la siguiente ejecución (*flaky test*).

Antes:

```java
int randomIndex = (int) (Math.random() * empty.size());
int value = Math.random() < 0.9 ? 2 : 4;
```

Después, con un `Random` propio al que se le puede fijar la semilla:

```java
private Random random;

public Board() {
    this(DEFAULT_SIZE, new Random());
}

public Board(int size) {
    this(size, new Random());
}

public Board(long seed) {
    this(DEFAULT_SIZE, new Random(seed)); // determinista
}

// al agregar una ficha
int randomIndex = random.nextInt(empty.size());
int value = random.nextInt(10) < 9 ? 2 : 4;
```

El juego sigue siendo aleatorio; los tests pueden usar `new Board(seed)` para obtener resultados reproducibles.

### `repOK()`: invariantes de representación

`repOK()` indica si un objeto está en un estado válido. Con `@CheckRep`, Randoop lo verifica mientras genera las secuencias.

`Board`:

```java
@CheckRep
public boolean repOk() {
    if (random == null) return false;
    if (grid == null) return false;
    if (size <= 0) return false;
    if (score < 0) return false;
    if (grid.length != size) return false;
    if (grid.length != grid[0].length) return false;

    for (int i = 0; i < size; i++) {
        for (int j = 0; j < size; j++) {
            Cell cell = grid[i][j];
            if (cell == null || !cell.repOk()) {
                return false;
            }
        }
    }
    return true;
}
```

`Cell`:

```java
@CheckRep
public boolean repOk() {
    if (value < 0) return false;
    if (value != 0 && !esPotenciaDeDos(value)) return false;
    return true;
}
```

### Resultados antes y después de `repOK()`
Etiquetas: `randoop-pre-repOK` y `randoop-post-repOK`. El cambio de determinismo ya estaba aplicado en las dos.

| Métrica | Antes de `repOK` | Después de `repOK` |
|---|---|---|
| JaCoCo: instrucciones | 74 % (413 / 1594 sin cubrir) | 76 % (402 / 1682 sin cubrir) |
| JaCoCo: ramas | 66 % (70 / 207 sin cubrir) | 69 % (72 / 233 sin cubrir) |
| JaCoCo: líneas sin cubrir | 81 / 292 | 92 / 315 |
| JaCoCo: métodos sin cubrir | 9 / 44 | 11 / 46 |
| PIT: line coverage | 72 % (209 / 290) | 71 % (222 / 313) |
| PIT: mutation coverage | 61 % (152 / 248) | 66 % (182 / 277) |
| PIT: test strength | 80 % (152 / 189) | 91 % (182 / 200) |

### Análisis

- La fuerza de los tests subió de 80 % a 91 % y la mutación de 61 % a 66 %.
- JaCoCo mejoró poco porque los métodos `repOk()` agregan código que los tests guardados **no ejecutan** (figura sin cubrir en el reporte). Randoop los usa al generar, pero no quedan llamadas en los tests de regresión.
- Si se descuenta `repOk()` de los totales del reporte posterior, la cobertura sería aproximadamente 80 % de instrucciones, 78 % de ramas y 76 % de líneas. La mutación sería 73 % (182 / 248).
- La mejora no se puede atribuir solo a `repOK()`: el archivo principal de Randoop pasó de 96 a 286 tests.

## Conclusiones

- Mejorar los tests a mano dio los mejores resultados: 91 % de ramas y 84 % de mutación.
- Verificar resultados (retorno, puntaje, estado) es lo que permite matar mutantes; ejecutar el código no alcanza.
- Para generar tests de regresión confiables, el código tiene que ser determinista o permitir controlar el azar.