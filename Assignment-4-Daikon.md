# Assignment 4 — Oracle Generation with Daikon


## Fase 1 — Instrumentación y recolección de trazas

Usamos Daikon 5.9.0 con Chicory. Colocamos `daikon.jar` en `lib/` y compilamos el proyecto y los tests con Maven (`mvn test-compile`), de modo que `target/classes` y `target/test-classes` quedaran disponibles para el classpath. Para limitar la instrumentación a las clases relevantes y no llenar la traza con clases de la biblioteca, filtramos los puntos de programa con:

```bash
PPT="ar.edu.unrc.game2048.Board|ar.edu.unrc.game2048.Cell"
```

Recolectamos trazas de tres fuentes distintas.

**Tests manuales** (`CellTest` y `BoardTest`, 54 tests). Los pasamos de JUnit 5 a JUnit 4 porque `org.junit.runner.JUnitCore` no ejecuta tests de JUnit 5 (Jupiter); el cambio fue de imports y quitar `@DisplayName`. Los tests de EvoSuite no se pudieron instrumentar porque `EvoRunner` usa su propio classloader y choca con Chicory (`initNotify(...) when initSet already contains ...`), así que no aportaron trazas.

```bash
java -cp "$CP" daikon.Chicory \
     --ppt-select-pattern="$PPT" \
     --output-dir=daikon-traces \
     org.junit.runner.JUnitCore \
     ar.edu.unrc.game2048.CellTest \
     ar.edu.unrc.game2048.BoardTest
```

**Suite de Randoop** (`randoopTests.RegressionTest`, que agrupa `RegressionTest0` a `RegressionTest8`). Genera tableros de más tamaños y estados que los tests manuales.

```bash
java -cp "$CP" daikon.Chicory \
     --ppt-select-pattern="$PPT" \
     --output-dir=daikon-traces \
     org.junit.runner.JUnitCore \
     randoopTests.RegressionTest
```

**Fuzzer del Assignment 3**: 10 secuencias de `RandomFuzzer(50, 100)` pasadas por `MainCLI`, guardando la traza en `daikon-traces/fuzzer.dtrace.gz`.

```bash
python3 -c "from fuzzer import RandomFuzzer; print(''.join(RandomFuzzer(50, 100).fuzz() for _ in range(10)))" | \
java -cp "lib/daikon.jar:target/classes" \
     daikon.Chicory \
     --ppt-select-pattern="ar\.edu\.unrc\.game2048\.(Board|Cell)" \
     --output-dir=daikon-traces \
     --dtrace-file=fuzzer.dtrace.gz \
     ar.edu.unrc.game2048.MainCLI
```


## Fase 2 — Inferencia de invariantes

Con las trazas ya cerradas, ejecutamos `daikon.Daikon` en un proceso separado sobre cada una. Por ejemplo, para la traza del fuzzer:

```bash
java -cp lib/daikon.jar daikon.Daikon \
     daikon-traces/fuzzer.dtrace.gz \
     > daikon-outputFuzzer.txt
```

Las salidas quedaron guardadas en `daikon-tests-propios.txt` (tests manuales), `daikon-tests-randoops-propios.txt` / `daikon-tests-randoop.txt` (Randoop) y `daikon-outputFuzzer.txt` (fuzzer), además de la traza `daikon-traces/fuzzer.dtrace.gz`.

Daikon lee la traza completa y contrasta las observaciones con una biblioteca de plantillas de invariantes: conserva las que se cumplen en todas las observaciones. Agrupa el resultado por punto de programa (`OBJECT`, `ENTER`, `EXIT`), que analizamos en la Fase 3. En las tres corridas `Cell` produjo 2 invariantes de objeto (`OBJECT`) y `Board` entre 11 y 13.

## Fase 3 — Inspección y evaluación de invariantes

### 3.1 Estructura de los puntos de programa

Daikon organiza las invariantes según el punto del programa al que pertenecen:

- `OBJECT`: invariantes de clase; describen el estado observable del objeto, el equivalente a nuestro `repOk()`.
- `ENTER`: precondiciones que se cumplen al entrar al método.
- `EXIT`: postcondiciones que se cumplen al salir del método. En este punto `orig(x)` se refiere al valor que tenía `x` al entrar.

### 3.2 Evaluación de invariantes

Para cada invariante nos preguntamos si era correcta, si era útil para detectar bugs, si ya estaba expresada en `repOk()` y si era demasiado fuerte (*too strong*). Usamos las categorías del assignment: **correcta y útil**, **correcta pero trivial**, **espuria / likely spurious** o **incorrecta**. Ninguna invariante resultó incorrecta en el sentido de contradecir las trazas; las que llamamos espurias son demasiado fuertes, porque se cumplen en lo observado pero no en todos los estados válidos del programa.

#### Invariantes de Cell

| Invariante | Dónde | Clasificación | Por qué |
|---|---|---|---|
| `this.value >= 0` | `OBJECT` (todas las corridas) | Correcta y útil | Es la propiedad básica de representación y está en `Cell.repOk()`. |
| `this.value >= ar.edu.unrc.game2048.Cell.EMPTY.value` | `OBJECT` (todas las corridas) | Correcta pero trivial | Como `EMPTY.value == 0`, no aporta nada que no diga ya `this.value >= 0`. |
| `value >= 0` | `Cell(int)` `ENTER` | Correcta y útil | El constructor rechaza valores negativos. Daikon no infiere la restricción completa de que el valor sea 0 o potencia de dos: sí infiere `is a power of 2` en métodos, pero no la combina con el caso vacío a nivel de objeto. |
| `(this.value == 0) <==> (return == true)` | `isEmpty()` `EXIT` | Correcta y útil | Expresa exactamente el comportamiento del método. |
| `2 * this.value - return.value == 0` | `mergeWith()` `EXIT` (fuzzer) | Correcta y útil | Fusionar duplica el valor de la celda. En las trazas manuales y de Randoop sólo se llegó a versiones más débiles como `return.value % this.value == 0` o `this.value < return.value`. |
| `this.value is a power of 2` | `canMergeWith()`, `isEmpty()` y `mergeWith()` `EXIT` (fuzzer) | Correcta pero parcial | Daikon sí tiene la plantilla de potencia de dos, pero sólo la afirma en puntos condicionados a que la celda no esté vacía; no la combina como `value == 0 || value es potencia de 2` para todo el objeto. |
| `this.value - return + 31 == 0` | `hashCode()` `EXIT` | Correcta pero trivial | Reproduce el código de `Objects.hash(value)` (`return = value + 31`); no expresa una regla del juego. |
| `this.value one of { 0, 2, 8 }` | `equals()` `EXIT` (fuzzer) | Espuria | Sólo refleja los valores usados en las trazas. Un `equals` entre dos celdas de 16 devuelve `true` y viola la lista. |
| `return.value one of { 4, 8 }` | `mergeWith()` `EXIT` (manuales) | Espuria | Con los tests manuales sólo se fusionaron valores chicos; una fusión válida 8 + 8 = 16 la rompe. Con Randoop pasó a `{ 4, 8, 64 }`, que sigue siendo espuria. |

#### Invariantes de Board

| Invariante | Dónde | Clasificación | Por qué |
|---|---|---|---|
| `this.grid != null` | `OBJECT` (todas) | Correcta y útil | Está en `Board.repOk()`. |
| `this.size == size(this.grid[])` | `OBJECT` (todas) | Correcta y útil | La cantidad de filas de la grilla coincide con `size`; está en `repOk()`. No alcanza para probar que la matriz sea cuadrada. |
| `this.size >= 1` | `OBJECT` (Randoop) | Correcta y útil | Equivale a `size > 0` de `repOk()`. Reemplazó a la versión espuria `this.size one of { 2, 3, 4 }`. |
| `this.score >= 0` | `OBJECT` (Randoop y fuzzer) | Correcta y útil | Está en `repOk()`. Con los tests manuales no aparecía porque sólo se observaban puntajes 0, 4 y 8. |
| `this.random != null` | `OBJECT` (todas) | Correcta pero trivial | El constructor siempre asigna un `Random`; además ya está en `repOk()`. |
| `this.score % DEFAULT_SIZE == 0` | `OBJECT` (Randoop y fuzzer) | Correcta y no trivial | Cada fusión suma una potencia de dos mayor o igual a 4, por lo que el puntaje siempre es múltiplo de 4. No está en `repOk()`, pero es una consecuencia del sistema de puntaje. |
| `this.size one of { 2, 3, 4 }` | `OBJECT` (manuales y fuzzer) | Espuria | El constructor acepta tamaños de 1 a 19. Sólo se construyeron tableros de esos tamaños en las trazas. |
| `this.score % this.size == 0` | `OBJECT` (manuales y fuzzer) | Espuria | Contraejemplo: un tablero de `size == 3` donde se fusionan dos fichas 2 queda con `score == 4`, y `4 % 3 != 0`. |
| `this.score != size(this.grid[])-1` | `OBJECT` (manuales y fuzzer) | Espuria | No surge de ninguna regla del juego. Contraejemplo: un tablero de `size == 1` con `score == 0`, o uno de `size == 5` con `score == 4`. |
| `ar.edu.unrc.game2048.Board.WINNING_VALUE > this.score` | `OBJECT` (todas) | Espuria | El puntaje es acumulativo: se puede superar 2048 y seguir jugando. Daikon la infirió porque las trazas no llegaron a partidas largas o no siguieron después de ganar. |
| `ar.edu.unrc.game2048.Board.WINNING_VALUE > this.size` | `OBJECT` (Randoop) | Correcta pero trivial | El constructor limita el tamaño a 1..19, así que 2048 > `size` se cumple siempre, pero no aporta nada. Si se sacara el límite, sería espuria. |
| `ar.edu.unrc.game2048.Board.DEFAULT_SIZE >= this.size` | `OBJECT` (manuales y fuzzer) | Espuria | Hay tableros válidos de tamaño mayor a 4. Desapareció con Randoop cuando se generaron tableros más grandes. |
| `this.size one of { 4, 10, 16 }` | `moveUp()` / `moveLeft()` `EXIT`, condición `return == true` (Randoop) | Espuria | Son sólo los tamaños en los que Randoop observó movimientos exitosos; un tablero válido de otro tamaño también se puede mover. |
| `(return == true) ==> (this.score == 0)` | `isWinningBoard()` `EXIT` | Espuria | Un tablero ganador en una partida real tiene puntaje mayor que 0; sólo se observaron tableros ganadores armados con puntaje 0. |
| `this.score >= orig(this.score)` | `moveUp()` / `moveDown()` / `moveLeft()` / `moveRight()` `EXIT` (Randoop y fuzzer) | Correcta y útil | El puntaje nunca disminuye al mover. Es una postcondición útil que no está en `repOk()` porque compara el estado anterior con el posterior. |
| `(return == false) ==> (this.score == orig(this.score))` | movimientos `EXIT` | Correcta y útil | Si el movimiento no cambia el tablero, no suma puntos. |
| `this.grid == orig(this.grid)` | movimientos `EXIT` | Correcta pero trivial | La referencia a la grilla no cambia entre movimientos; se modifica su contenido, no el arreglo. |

### 3.3 Ampliar la cobertura de las trazas y volver a correr

Las tres corridas mostraron que lo que más cambia los resultados no es la herramienta sino la variedad de las trazas:

- **Tests manuales**: al ejercitar pocos tamaños y estados aparecieron muchas invariantes espurias, como `this.size one of { 2, 3, 4 }`, `this.score one of { 0, 4, 8 }`, `this.score % this.size == 0` o `DEFAULT_SIZE >= this.size`. Igual permitieron redescubrir las propiedades estructurales básicas.
- **Randoop**: al generar tableros de más tamaños y estados, varias restricciones se corrigieron. `this.size one of { 2, 3, 4 }` pasó a `this.size >= 1`, `this.score one of { 0, 4, 8 }` pasó a `this.score >= 0`, `this.score % this.size == 0` pasó a `this.score % DEFAULT_SIZE == 0` y desapareció `DEFAULT_SIZE >= this.size`. Pero también aparecieron invariantes raras como `this.row == 35` o `this.size one of { 1, 4 }`, que hay que filtrar a mano.
- **Fuzzer**: mejoró el puntaje y las postcondiciones de métodos (por ejemplo, en `mergeWith` llegó a `2 * this.value - return.value == 0` y a `return.value is a power of 2`), pero no pudo corregir las restricciones de tamaño porque `MainCLI` siempre crea tableros 4x4. A nivel `OBJECT` se mantuvieron `this.size one of { 2, 3, 4 }`, `DEFAULT_SIZE >= this.size` y `this.score % this.size == 0`, y en la construcción por defecto infirió `DEFAULT_SIZE == this.size`; todas siguen siendo espurias. Tampoco aportó invariantes de objeto nuevas y útiles, y apareció ruido como `this.random has only one value`.

En resumen, ampliar las trazas eliminó varias invariantes espurias y corrigió las restricciones de tamaño y puntaje, pero no es garantía de mejora: también puede introducir nuevas invariantes espurias que hay que revisar a mano. El fuzzer no ayudó con los invariantes de objeto porque `MainCLI` no varía el tamaño del tablero.

## Fase 4 — Comparación

### 4.1 Daikon vs. `repOK()`

Recordemos qué valida nuestro `repOK()`:

- En `Cell`: que `value` no sea negativo y que sea 0 o una potencia de dos.
- En `Board`: que `random` y `grid` no sean nulos, que `size > 0`, que `score >= 0`, que la matriz sea cuadrada (`grid.length == size` y `grid.length == grid[0].length`) y que cada celda no sea nula y cumpla `cell.repOk()`.

Daikon redescubrió una parte de esas invariantes:

- En `Cell`: `value >= 0`.
- En `Board`: `grid != null`, `size == size(grid[])`, `grid[] elements != null`, `random != null` y, con Randoop, `score >= 0` y `size >= 1`.

No pudo capturar las propiedades más importantes del dominio:

- En `Cell`, la combinación `value == 0 || value es potencia de 2` a nivel de objeto. Daikon sí infiere `is a power of 2` en varios métodos (por ejemplo, cuando `isEmpty()` devuelve `false` o cuando `canMergeWith()` devuelve `true`), pero no la une con el caso vacío en una única invariante de clase.
- En `Board`, que la grilla sea cuadrada, que cada celda sea válida (`cell.repOk()`) y el límite superior `size < 20` del constructor. Daikon sólo observa valores de variables y valores de retorno; no llama a métodos como `cell.repOk()`, y sus plantillas no expresan bien relaciones entre todos los elementos de la matriz.

A cambio, Daikon encontró relaciones entrada-salida que no teníamos en `repOk()`: que `score` nunca baja al mover, que un movimiento sin efecto no cambia el puntaje, que `mergeWith()` duplica el valor y que `isEmpty()` se corresponde con `value == 0`. Tampoco agregamos `score % DEFAULT_SIZE == 0`, que es consecuencia del sistema de puntaje pero no surge de las reglas de representación. No modificamos `repOk()` a partir de Daikon: las postcondiciones encontradas comparan el estado anterior con el posterior y sirven como aserciones dentro de esos métodos o en los tests.

### 4.2 Daikon vs. oráculos manuales y automáticos

| Fuente | Cómo se producen los oráculos | Fortalezas | Debilidades |
|---|---|---|---|
| Aserciones manuales | Escritas a mano | Precisas y significativas; en el proyecto encontraron bugs reales | Costo alto; pueden faltar casos |
| `repOK()` | Escrito a mano | Reutilizable, se chequea siempre | Sólo consistencia estructural; no detecta errores de lógica |
| Aserciones de regresión de Randoop | Observadas en una corrida | Automáticas | Frágiles, poco significativas; congelan el comportamiento actual |
| Aserciones de EvoSuite | Evolucionadas para maximizar cobertura | Automáticas, alta cobertura | A menudo son de regresión |
| Invariantes de Daikon | Inferidas de muchas ejecuciones | Generalizan entre ejecuciones; redescubrió gran parte de `repOk()` | Dependen de la calidad de las trazas; pueden ser espurias |

Si medimos los oráculos por detección de bugs, los más útiles fueron los manuales: los `assert` de los tests y `repOk()` son los que expresan las reglas reales del 2048 y los únicos que encontraron bugs reales. Los bugs que reportamos son errores de lógica: el programa hace algo mal, pero el tablero sigue siendo un estado válido. Por eso `repOk()` no los detecta, ya que sólo chequea consistencia estructural, y los asserts de regresión tampoco, porque congelan lo que el código hace hoy aunque sea incorrecto.

Si medimos por cobertura o calidad de suite, las herramientas automáticas aportan más: EvoSuite llegó a 89,9 % de cobertura y Randoop a 91 % de mutantes muertos después de `repOk()`, pero con oráculos de regresión. Daikon ocupa un lugar complementario: redescubrió gran parte de `repOk()` y encontró pre y postcondiciones útiles que no habíamos escrito, como `score >= orig(score)` en los movimientos o que `mergeWith()` duplica el valor. Sin embargo, depende totalmente de la calidad de las trazas: con los tests manuales generó muchas invariantes espurias, con Randoop se corrigieron varias pero aparecieron otras, y con el fuzzer aparecieron buenas postcondiciones pero no nuevas invariantes de objeto porque `MainCLI` siempre juega en tableros 4x4.

## Conclusión

Resolvimos el assignment recorriendo sus cuatro fases: instrumentamos `Cell` y `Board` con Chicory a partir de los tests manuales, Randoop y el fuzzer; inferimos las invariantes con Daikon; las clasificamos en correctas y útiles, triviales o espurias; y comparamos los resultados con `repOk()` y con los oráculos de los assignments anteriores. Daikon es una herramienta útil para proponer invariantes y encontrar pre y postcondiciones, pero no reemplaza ni a `repOk()` ni a los oráculos manuales: depende de la variedad de las trazas y siempre requiere revisar y filtrar las invariantes espurias a mano.
