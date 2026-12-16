# Assignment 3

## Comparación: EvoSuite vs Randoop

| Métrica                  | EvoSuite                      | Randoop (pre-repOK)             | Randoop (post-repOK)            |
| ------------------------ | ----------------------------- | ------------------------------- | ------------------------------- |
| Cantidad de tests        | 77                            | mucha cantidad todos aleatorios | mucha cantidad todos aleatorios |
| Cobertura global (instr) | **89.9%**                     | 74.1%                           | 76.1%                           |
| Cobertura global (ramas) | **89.4%**                     | 66.2%                           | 69.1%                           |
| Cell                     | **97.7%** (169/173)           | 56.4%                           | 82.1%                           |
| Board                    | **98.9%** (1236/1250)         | 83.5%                           | 83.2%                           |
| Board.Position           | **100%**                      | 87.7%                           | 74.0%                           |
| Board.Direction          | 100%                          | 100%                            | 100%                            |
| MainCLI                  | 0% (sin tests generados)      | 0%                              | 0%                              |
| Mutación (PIT)           | no medido                     | 80.4% (152/248)                 | **91.0%** (182/277)             |
| Stabilidad               | alta (mockea no-determinismo) | 5 errores                       | idem                            |

## Ventajas de EvoSuite

- Tiene mayor cobertura:
- Tests mínimos: elimina tests redundantes
- **Determinismo**: mockea el no-determinismo haciendo que no sean al azar
- **Tests de excepción**: genera casos que cubren caminos de error , útiles para validar pre/postcondiciones.
- genera regression y assert ajustados

## Ventajas de Randoop

- Es simple
- Es mucho mas rapido en el tiempo y la cantidad de test que genera

## Desventajas de EvoSuite

- Complejidad en la lectura de los test
- Es mas costoso y lleva mas tiempo

## Desventajas de Randoop

- \*\*Cobertura baja
- Tiene test redundantes
- No tiene determinismo
- Los oraculos tienden a ser mas genericos

## Similitudes

- Ambos producen regression assertions.
- Ambos generan tests de excepción y los anotan como tales.
- Ambos requieren un paso de **filtrado/limpieza** del output antes de usar como suite de regresión.

## Diferencias

Evosouite: genera suites atraves de la busqueda evolutiva minetras que randoop es alaeatoria, el criterio que usa evosuite es la cobertura , randoop usa como guia los contrato del objeto.La cantidad de test es mas baja en evosouite y randoop muchisimos. Ademas evosuite cuenta con un mockeo propio cosa que randoop no

## Conclusión

Evosuite logro mejores resultados en el proyecto abaracando mas cobertura con mucha menos cantidad de test incluso cuando el randoop tenia el repOk, lo que no se pudo comparar es la mutación.

## Descripción del fuzzer
Para implementar la técnica de fuzzing se desarrollaron dos componentes principales: un generador de entradas (Fuzzer) y un ejecutor (Runner).

RandomFuzzer. Esta clase recibe como parámetros una longitud mínima y una longitud máxima para las secuencias de movimientos. Al invocar el método fuzz(), se selecciona aleatoriamente una cantidad de movimientos dentro del intervalo establecido. Posteriormente, cada movimiento se genera mediante la selección aleatoria de una tecla perteneciente al conjunto de entradas válidas del juego (w, a, s, d).

Las teclas generadas se separan mediante saltos de línea, de manera que cada una sea interpretada como una entrada independiente a través de la entrada estándar del programa. Finalmente, se agrega la tecla q, que permite finalizar la ejecución de forma controlada.

CLIRunner. Esta clase es responsable de ejecutar MainCLI como un subproceso de Java, utilizando la opción -ea para habilitar las aserciones durante la ejecución. La secuencia generada por el fuzzer se proporciona mediante la entrada estándar, mientras que se capturan la salida estándar, la salida de error y el código de finalización del proceso.

Además, se establece un tiempo máximo de ejecución de 10 segundos, con el objetivo de evitar que una ejecución permanezca bloqueada indefinidamente.

Cada ejecución se clasifica en una de las siguientes categorías:

PASS: el programa finaliza con código de salida cero y no produce mensajes en la salida de error.

FAIL: el programa finaliza con un código de salida distinto de cero o genera mensajes en la salida de error. Esto puede indicar la presencia de excepciones, errores de aserción u otros problemas durante la ejecución.

UNRESOLVED: se excede el tiempo máximo establecido, por lo que no es posible determinar el resultado de la ejecución.

## Ejecución
El método main() se encarga de configurar el experimento mediante la creación de una instancia de RandomFuzzer y otra de CLIRunner.
A continuación, se realizan 50 iteraciones. En cada una se genera una nueva secuencia de movimientos mediante el método fuzz(), se ejecuta el programa utilizando el runner y se registra el resultado obtenido.
Finalmente, se presenta un resumen con la cantidad de ejecuciones correspondientes a cada categoría de clasificación.

## Resultados
Para la experimentación se utilizaron secuencias de entre 100 y 250 movimientos, realizando un total de 50 ejecuciones.

Los resultados obtenidos no evidenciaron fallos durante las ejecuciones realizadas. Sin embargo, esto no permite concluir que el programa se encuentre libre de defectos, sino únicamente que las entradas generadas no lograron exponer comportamientos incorrectos bajo las condiciones evaluadas.
Una de las principales limitaciones de esta implementación es que el generador utiliza exclusivamente entradas pertenecientes al dominio válido del juego. Por lo tanto, no se evalúa el comportamiento del programa frente a entradas malformadas o inesperadas, lo que restringe el alcance de la exploración realizada.

## Conclusión general
Con el objetivo de evaluar distintas estrategias de generación automática de pruebas y detección de defectos, se experimentó con tres técnicas: fuzzing, Randoop y EvoSuite. Los resultados permitieron observar que cada herramienta aborda el proceso de testing desde una perspectiva diferente, por lo que sus aportes y alcances no son equivalentes.
 
El fuzzer se orienta a explorar el comportamiento del programa mediante la generación de secuencias de entradas y la observación de los resultados de ejecución. En este caso, las pruebas se realizaron sobre la interfaz de línea de comandos del juego 2048, verificando que las ejecuciones finalizaran correctamente y sin errores reportados. Los resultados no evidenciaron fallos durante las ejecuciones normales, lo que sugiere que la aplicación presenta un comportamiento estable frente a las secuencias aleatorias de movimientos evaluadas.
Por su parte, Randoop genera automáticamente secuencias de invocaciones a métodos y permite detectar comportamientos inesperados, excepciones y posibles violaciones de contratos entre métodos. Durante la experimentación, varios de los tests generados inicialmente no pudieron ejecutarse correctamente debido a que alcanzaban el límite de iteraciones establecido (Loop has been executed more times than the allowed 10000), por lo que fue necesario filtrarlos. A pesar de esta limitación, la herramienta obtuvo resultados satisfactorios en el análisis mediante mutaciones, logrando eliminar el 91 % de los mutantes durante la fase posterior a repOK.
Finalmente, EvoSuite se destacó por generar conjuntos de pruebas con buenos niveles de cobertura de líneas y ramas utilizando una cantidad relativamente reducida de tests. Su estrategia de búsqueda evolutiva permitió obtener una suite de pruebas más compacta y orientada a los criterios de cobertura establecidos. Sin embargo, durante la experimentación no se identificaron defectos adicionales mediante esta herramienta.

En función de los resultados obtenidos, se puede concluir que las tres técnicas presentan ventajas complementarias. En el contexto del proyecto 2048, el fuzzing permitió evaluar la estabilidad de la interfaz frente a secuencias aleatorias de movimientos; Randoop resultó útil para analizar contratos y evaluar la efectividad de las pruebas mediante mutaciones; mientras que EvoSuite se destacó en la generación de pruebas orientadas a maximizar la cobertura del código.


# Assignment 4

## Los comandos que usamos para correr e instrumentar las trazas fueron, para

-Trazas sobre los test manuales
-Trazas sobre los test de randoop:
-Trazas sobre el fuzzer

Manuales:

```
java -cp $cp daikon.Chicory `
>>      '--ppt-select-pattern=ar.edu.unrc.game2048.Board|ar.edu.unrc.game2048.Cell' `
>>      --output-dir=daikon-traces `
>>      org.junit.runner.JUnitCore `
>>      ar.edu.unrc.game2048.CellTest `
>>      ar.edu.unrc.game2048.BoardTest
```

Randoop:

```
java -cp $cp daikon.Chicory `
>>      '--ppt-select-pattern=ar.edu.unrc.game2048.Board|ar.edu.unrc.game2048.Cell' `
>>      --output-dir=daikon-traces `
>>      org.junit.runner.JUnitCore `
>>      randoopTests.RegressionTest
```

Fuzzer:

```
python3 -c "from fuzzer import RandomFuzzer; print(''.join(RandomFuzzer(50, 100).fuzz() for _ in range(10)))" | \
java -cp "lib/daikon.jar:target/classes" \
daikon.Chicory \
--ppt-select-pattern="ar\.edu\.unrc\.game2048\.(Board|Cell)" \
--output-dir=daikon-traces \
--dtrace-file=fuzzer.dtrace.gz \
ar.edu.unrc.game2048.MainCLI
```

```
java -cp lib/daikon.jar daikon.Daikon \
  daikon-traces/fuzzer.dtrace.gz \
  > daikon-outputFuzzerOnly.txt
```

## Invariantes Test Manuales

### Invariantes Board

1-`this.score != size(this.grid[])-1`
Es una invariante espuria (too strong): se cumple en las trazas observadas, pero no en todos los tableros válidos. Contraejemplo: un tablero de size == 1 con score == 0, o uno de size == 5 con score == 4, donde score == size(grid)-1.
2-`this.size == size(this.grid[])` esta es una invariante correcta que incluso coincide con nuestra misma invariante del repOK
3-`this.size one of { 2, 3, 4 } `
esta es una invariante espuria (too strong) generada a causa de que en los test manuales definimos pocos casos de prueba, con tableros que no tenían mayor tamaño que 4. Daikon infirió que, como no se construían tableros más grandes en la suite de test, era una invariante.
4-`this.score % this.size == 0` es una invariante espuria (too strong), no trivial: score y size son campos distintos. Contraejemplo: un tablero de size == 3 donde se fusionan dos fichas 2 queda con score == 4, y 4 % 3 != 0.
5-`this.grid != null` esta es una invariante correcta y útil; ya está en repOK.

### Invariantes Cell

1-`this.value >= 0` Esta es una invariante correcta que ya está reflejada en el repOK
2-`this.value >= ar.edu.unrc.game2048.Cell.EMPTY.value` esta es una invariante correcta pero no aporta nada que la invariante anterior no refleje

## Invariantes test Randoop

### Invariantes Board

1-`ar.edu.unrc.game2048.Board.WINNING_VALUE > this.score` es una invariante espuria (too strong): el score es acumulativo, así que se puede superar 2048 y seguir jugando. Daikon la infirió porque las trazas de Randoop no llegan a una partida larga o no siguen jugando después de ganar.
2-`ar.edu.unrc.game2048.Board.WINNING_VALUE > this.size` es correcta pero trivial: el constructor limita el tamaño a 1..19, así que 2048 > size se cumple siempre, pero no aporta nada. Si sacáramos el límite, sería espuria.
3-`this.score % ar.edu.unrc.game2048.Board.DEFAULT_SIZE == 0` es correcta y no trivial: cada fusión suma una potencia de dos mayor o igual a 4, por lo que el score siempre es múltiplo de 4. No está en repOK, pero es una consecuencia del sistema de puntaje.
4-`this.random != null` es correcta pero trivial: el constructor siempre asigna un Random; ya está en repOK.
5-`this.score >= 0` es correcta y útil; ya está en repOK.

## Conclusión parcial

Lo que más cambió entre las tres corridas no fue la herramienta, sino la variedad de las trazas. Con los tests manuales, Daikon vio pocos estados y sacó invariantes que servían solo para esos casos. Cuando sumamos Randoop, que arma tableros de distintos tamaños y estados, varias de esas restricciones se corrigieron: `this.size one of { 2, 3, 4 }` pasó a `this.size >= 1`, `this.score one of { 0, 4, 8 }` a `this.score >= 0`, `this.score % this.size == 0` a `this.score % DEFAULT_SIZE == 0`, y desapareció `DEFAULT_SIZE >= this.size`. Pero sumar trazas tampoco es garantía de mejora ya que también aparecieron invariantes raras como `this.row == 35` o `this.size one of { 1, 4 }`, que hay que filtrar a mano.
La comparación con el fuzzer nos muestra que en el score mejoró (`this.score >= 0` y `this.score % DEFAULT_SIZE == 0`), pero en el tamaño no pudo corregir nada porque `MainCLI` siempre crea tableros 4x4, y en vez de `this.size one of { 2, 3, 4 }` infirió `DEFAULT_SIZE == this.size`, que sigue siendo espuria. Tampoco aportó invariantes de objeto nuevas y útiles: aparecieron espurias como `this.random has only one value`, `this.value > Cell.EMPTY.value` en `Cell(int).

Si comparamos con `repOK()`, Daikon redescubrió las invariantes estructurales básicas (`size == size(grid)`, `grid != null`, `grid[] elements != null`, `random != null`, `score >= 0` y, con Randoop, `size >= 1`). Lo que no pudo capturar son las propiedades más importantes del dominio: que cada `Cell` sea 0 o potencia de dos como invariante de clase, que la grilla sea cuadrada, que cada celda cumpla `cell.repOk()`, o el límite `size < 20` del constructor. Esto muestra el límite de Daikon este sí infiere `this.value is a power of 2` cuando `value != 0`, pero no lo combina en algo como `value == 0 || value es potencia de 2` para todo el objeto. Pero encontró cosas que no teníamos en `repOK()`, como `score % DEFAULT_SIZE == 0` y postcondiciones que sirven para agregar como aserciones en los tests .

## Respuesta Fase 4.2

Para este programa, si lo medimos por detección de bugs, las aserciones manuales
fueron las que dieron los oráculos más útiles, porque fueron las únicas que
encontraron bugs reales.
Los bugs que reportamos son errores de lógica. El programa hace algo mal, pero el
tablero sigue siendo válido. Por eso repOK() no los detecta, ya que solo chequea
que el estado sea consistente. Con las aserciones de regresión pasa algo parecido,
se generan a partir de lo que hace el código, así que si el código tiene el bug,
el assert tiende a dar por bueno el resultado incorrecto.

En cambio, si lo medimos por cobertura, calidad de la suite o exploración de
estados, las otras herramientas aportaron más:

- Randoop y EvoSuite: cobertura (EvoSuite 89,9 %) y calidad de la suite
  (Randoop 91 % de mutantes muertos), pero con oráculos de regresión.
- repOK(): controla que el estado sea consistente, pero no detecta errores de lógica.
- Daikon: redescubrió gran parte de repOK() y generó varias invariantes espurias
  por trazas poco variadas.
