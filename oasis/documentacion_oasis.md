# Refinamiento de aserciones con OASIs y un LLM — Caso de estudio: `Cell` (2048)

## 1. Objetivo

Implementar una versión sencilla de la herramienta **OASIs** (*Test Oracle Assessment and Improvement*) usando un LLM por API, y aplicarla a una aserción débil de la clase `Cell` del proyecto 2048, obtenida a partir de Daikon.

La idea de OASIs es **dar feedback al usuario** para que refine la aserción; la decisión final siempre la toma el usuario.

| Problema de la aserción | Qué significa | Qué busca la herramienta |
|---|---|---|
| Falso positivo (FP) | Es demasiado fuerte: falla en una ejecución correcta | Un test válido que la haga fallar |
| Falso negativo (FN) | Es demasiado débil: no detecta una ejecución incorrecta | Un mutante que la aserción no mata |

Se asume que el programa original es correcto.

---

## 2. Punto de partida: la aserción de Daikon

Daikon, aplicado a `Cell`, produjo invariantes débiles sobre `value`. Nos quedamos con esta aserción, puesta al final del constructor:

```java
public Cell(int value) {
    if (value < 0) {
        throw new IllegalArgumentException("Cell value cannot be negative: " + value);
    }
    if (value != 0 && !esPotenciaDeDos(value)) {
        throw new IllegalArgumentException("Cell value must be a power of 2 ");
    }
    this.value = value;
    assert this.value >= 0;
}
```

La especificación de la clase dice que una celda es vacía (`0`) o una potencia de dos (`2, 4, 8, ...`). La aserción `this.value >= 0` solo controla el signo, así que sospechamos que es **demasiado débil**.

---

## 3. Verificación manual con un mutante propio

Antes de usar un LLM comprobamos a mano que la aserción es débil y que el verificador funciona (los `assert` se ejecutan con `java -ea`).

**Mutante propio:** en una copia de `Cell.java` borramos el control de potencia de dos del constructor.

```java
// original
if (value != 0 && !esPotenciaDeDos(value)) {
    throw new IllegalArgumentException("Cell value must be a power of 2 ");
}

// mutante: se eliminó el bloque anterior
```

**Test:**

```java
import ar.edu.unrc.game2048.Cell;

public class PruebaCell {
    public static void main(String[] args) {
        try {
            System.out.println(new Cell(3).getValue());
        } catch (IllegalArgumentException e) {
            System.out.println("rechazado");
        }
    }
}
```

**Verificador (`oasis.py`):** compila y ejecuta el test con el programa original y con el mutante, y compara.

| Programa | Salida | Estado |
|---|---|---|
| Original | `rechazado` | OK |
| Mutante | `3` | OK (el `assert` no falló) |

El mutante se comporta distinto y la aserción `this.value >= 0` no lo detecta: **falso negativo confirmado**.

**Aserción refinada manualmente:**

```java
assert this.value == 0 || (this.value >= 2 && (this.value & (this.value - 1)) == 0);
```

Con esta aserción se espera que el mutante falle con `AssertionError`, es decir, que quede detectado. Escribimos la condición completa y no llamamos a `esPotenciaDeDos`, porque un mutante podría romper también ese método.

---

## 4. La herramienta: OASIs con un LLM

### 4.1 Cómo funciona

El script `oasis_llm.py` automatiza lo que hicimos a mano, pero el test y el mutante los genera un LLM. El principio central es que **el LLM propone y la herramienta verifica ejecutando**; nunca se confía en lo que dice el modelo.

1. **Entrada:** el archivo Java con el `assert` a evaluar.
2. **Consulta al LLM:** se envía el código a un modelo gratuito por API (OpenRouter) con un prompt según el modo.
3. **Falso positivo:** se le pide un test válido que haga fallar algún `assert`. Se confirma si, al correrlo sobre el programa **original**, salta un `AssertionError` originado en el `assert` de `Cell.java`.
4. **Falso negativo:** se le pide un **mutante** (el programa con un único error) y un test. Se confirma si el mutante compila, **se comporta distinto** del original (salida diferente) y **ningún `assert` falla**.
5. **Descartes automáticos:** respuestas con formato inválido, tests que usan `assert` propios y mutantes que modifican las líneas con `assert`.
6. **Orden y límites:** primero se buscan falsos positivos y después falsos negativos, hasta 3 intentos de cada tipo; se detiene en el primer problema confirmado.
7. **Feedback al usuario:** la herramienta muestra el test o mutante que sirvió de evidencia y **no modifica la aserción**. La decisión de refinarla la tomamos nosotros.

Restricciones: el `assert` debe estar escrito en **una sola línea**, y que no se encuentre nada significa solo que no se halló un contraejemplo en esos intentos, no que la aserción sea perfecta.

### 4.2 Qué uso le damos

Seguimos el ciclo del ejemplo de Jahangirova et al. (ISSTA 2016): en cada iteración corremos la herramienta, analizamos la evidencia, refinamos la aserción a mano y volvemos a correr. Los falsos positivos empujan la aserción a ser más débil y los falsos negativos a ser más fuerte. Terminamos cuando ninguna búsqueda encuentra contraejemplos.

### 4.3 Ejecución

```powershell
$env:OPENROUTER_API_KEY="tu_key"
python oasis\oasis_llm.py
```

La evidencia de cada corrida (respuesta del LLM, mutante y test) se guarda en carpetas, que conservamos por iteración (`llm_iteracion_N`).

---

## 5. Iteraciones

### Iteración 1 — Falso negativo en el constructor

**Aserción evaluada:**

```java
assert this.value >= 0;
```

**Resultado:** falso negativo. (Los intentos de falso positivo no recibieron respuesta a tiempo; el modelo que respondió fue `nvidia/nemotron-3-ultra-550b-a55b:free`.)

**Mutante del LLM** (`esPotenciaDeDos`, se cambió el 2 por un 1):

```java
// original
private boolean esPotenciaDeDos(int x) {
    return x >= 2 && (x & (x - 1)) == 0;
}

// mutante
private boolean esPotenciaDeDos(int x) {
    return x >= 1 && (x & (x - 1)) == 0;
}
```

**Test generado** (fragmento):

```java
Cell c = new Cell(1);
System.out.println("Cell(1) creado: " + c.getValue());
```

| Programa | `new Cell(1)` |
|---|---|
| Original | `rechazado` |
| Mutante | `Cell(1) creado: 1` |

El mutante crea una celda inválida (1 no es 0 ni una potencia de dos a partir de 2, según la clase) y `value >= 0` no lo detecta.

**Mejora de la aserción** (la misma que habíamos propuesto a mano):

```java
assert this.value == 0 || (this.value >= 2 && (this.value & (this.value - 1)) == 0);
```

---

### Iteración 2 — Falso negativo en `canMergeWith`

**Aserción evaluada:** la del constructor refinada en la iteración 1. Esta aserción solo controla que el valor de la celda sea válido; no dice nada de las fusiones y la asercion que asumimos en canMergeWith():

```java
assert true;
```
**Resultado:** falso negativo (modelo `meta/muse-ember-1.1:free`).

**Mutante del LLM** (`canMergeWith`):

```java
// original
return this.value == other.value;

// mutante
return this.value != other.value;
```

**Test generado** (fragmento):

```java
Cell dos = new Cell(2);
Cell dos2 = new Cell(2);
Cell cuatro = new Cell(4);
System.out.println(dos.canMergeWith(dos2));
System.out.println(dos.canMergeWith(cuatro));
System.out.println(dos.mergeWith(dos2));
System.out.println(dos.mergeWith(cuatro));
```

Salida de las llamadas relevantes:

| Llamada | Original | Mutante |
|---|---|---|
| `dos.canMergeWith(dos2)` | `true` | `false` |
| `dos.canMergeWith(cuatro)` | `false` | `true` |
| `dos.mergeWith(dos2)` | `4` | `rechazado` |
| `dos.mergeWith(cuatro)` | `rechazado` | `4` |

El mutante fusiona un 2 con un 4, genera un `Cell(4)` válido y el `assert` del constructor no falla. La aserción no relaciona el resultado con las celdas que se fusionan.

**Mejora de la aserción:** agregamos una postcondición en `mergeWith`, escrita en una sola línea y sin llamar a `canMergeWith`:

```java
public Cell mergeWith(Cell other) {
    if (!canMergeWith(other)) {
        throw new IllegalArgumentException(
                "Cannot merge cells: " + this + " and " + other
        );
    }
    Cell cellnew = new Cell(this.value * 2);
    assert (cellnew.value == this.value*2 && cellnew.value == other.value*2);
    return cellnew;
}
```

Detecta este mutante y también uno que, por ejemplo, multiplique por 4.

---

### Iteración 3 — Falso negativo con celdas vacías

**Aserción evaluada:** las del constructor y de `mergeWith` de la iteración 2.

**Resultado:** falso negativo.

**Mutante del LLM** (`canMergeWith`, se eliminó el `if` de las celdas vacías):

```java
// original
public boolean canMergeWith(Cell other) {
    if (other == null) {
        throw new NullPointerException();
    }
    if (this.isEmpty() && other.isEmpty()) {
        return false;
    }
    return this.value == other.value;
}

// mutante
public boolean canMergeWith(Cell other) {
    if (other == null) {
        throw new NullPointerException();
    }
    return this.value == other.value;
}
```

Con el mutante, dos celdas vacías pasan a poder fusionarse (`0 == 0`). La aserción de la iteración 2 sigue cumpliéndose en ese caso (`0 == 0` y `0 == 0 * 2`), por eso no lo detecta.

**Mejora de la aserción:** exigimos que las celdas fusionadas no sean vacías.

```java
    Cell cellnew = new Cell(this.value * 2);
    assert (cellnew.value == this.value*2 && cellnew.value == other.value*2 && cellnew.value != 0);
    return cellnew;
```

---

### Iteración 4 — Sin contraejemplos

**Aserciones evaluadas:** las dos finales (constructor y `mergeWith`).

**Resultado:** la herramienta no confirmó ningún falso positivo ni ningún falso negativo en los intentos realizados. Siguiendo el ciclo de OASIs, aceptamos las aserciones y terminamos el proceso.

---

## 6. Resumen de la evolución

| Iteración | Aserción evaluada         | Resultado | Mutante | Mejora                            |
|---|---------------------------|---|---|-----------------------------------|
| 0 (Daikon) | `this.value >= 0`         | Débil en la verificación manual | Borrar el control de potencia de dos | Refinada a mano                   |
| 1 | `this.value >= 0`         | Falso negativo | `esPotenciaDeDos`: `x >= 2` por `x >= 1` | Valor 0 o potencia de dos desde 2 |
| 2 | Constructor + `mergeWith`  | Falso negativo | `canMergeWith`: `==` por `!=` | Postcondición en `mergeWith`      |
| 3 | Constructor + `mergeWith` | Falso negativo | `canMergeWith`: sin el `if` de celdas vacías | Agregar `cellnew.value != 0`      |
| 4 | Constructor + `mergeWith` | Sin contraejemplos | — | Se aceptan                        |

**Aserciones finales:**

```java
// Constructor
assert this.value == 0 || (this.value >= 2 && (this.value & (this.value - 1)) == 0);

// mergeWith
assert (cellnew.value == this.value*2 && cellnew.value == other.value*2 && cellnew.value != 0);
```

---

## 7. Conclusiones y límites

- Las aserciones refinadas pasaron de controlar solo el signo a expresar la especificación de `Cell`: valores válidos y fusiones correctas.
- Cada refinamiento salió de la evidencia concreta que entregó la herramienta, y la decisión la tomamos nosotros, como plantea OASIs.
- La búsqueda es **acotada**: pocos intentos por modo y modelos gratuitos que a veces no responden o devuelven formato inválido. En particular, algunos intentos de falso positivo no obtuvieron respuesta, así que esa búsqueda fue débil.
- Que la iteración 4 no encuentre nada no demuestra que las aserciones sean perfectas; indica que no se halló un contraejemplo en esos intentos.
- Un mutante cuya salida no difiere de la del original podría ser equivalente; por eso la herramienta confirma solo mutantes con comportamiento observable distinto.
