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

> Cada iteración: **aserción evaluada → corrida de OASIs → contraejemplo (mutante + test) → lectura → aserción propuesta para la siguiente iteración**.

---

### Iteración 1 — Falso negativo en el constructor

**Aserción evaluada (punto de partida, Daikon)**

```java
assert this.value >= 0;
```

**Corrida:** falso negativo confirmado (`fn3`). Los intentos de falso positivo no recibieron respuesta a tiempo; el modelo que respondió fue `nvidia/nemotron-3-ultra-550b-a55b:free`.

**Contraejemplo**

Mutante (`esPotenciaDeDos`: `2` → `1`):

```java
// original
return x >= 2 && (x & (x - 1)) == 0;

// mutante
return x >= 1 && (x & (x - 1)) == 0;
```

Test:

```java
Cell c = new Cell(1);
System.out.println("Cell(1) creado: " + c.getValue());
```

| | `new Cell(1)` |
|---|---|
| Original | `rechazado` |
| Mutante | `Cell(1) creado: 1` |

**Lectura:** el mutante acepta un valor inválido (`1`) y la aserción no se entera (`1 >= 0`). Es demasiado débil: solo controla el signo, **no mata al mutante** → falso negativo.

**Aserción propuesta para la iteración 2** (la misma que habíamos propuesto a mano):

```java
assert this.value == 0 || (this.value >= 2 && (this.value & (this.value - 1)) == 0);
```

Se escribe la condición completa y sin llamar a `esPotenciaDeDos`, porque un mutante podría romper también ese método.

---

### Iteración 2 — Falso negativo en `canMergeWith`

**Aserción evaluada (propuesta en la iteración 1)**

```java
assert this.value == 0 || (this.value >= 2 && (this.value & (this.value - 1)) == 0);
```

Para las fusiones no había aserción real; se asumía `assert true` en `canMergeWith`:

```java
assert true;
```

**Corrida:** falso negativo confirmado (modelo `meta/muse-ember-1.1:free`). El intento de falso positivo no se confirmó.

**Contraejemplo**

Mutante (`canMergeWith`):

```java
// original
return this.value == other.value;

// mutante
return this.value != other.value;
```

Test:

```java
Cell dos = new Cell(2);
Cell dos2 = new Cell(2);
Cell cuatro = new Cell(4);
System.out.println(dos.canMergeWith(dos2));
System.out.println(dos.canMergeWith(cuatro));
System.out.println(dos.mergeWith(dos2));
System.out.println(dos.mergeWith(cuatro));
```

| Llamada | Original | Mutante |
|---|---|---|
| `dos.canMergeWith(dos2)` | `true` | `false` |
| `dos.canMergeWith(cuatro)` | `false` | `true` |
| `dos.mergeWith(dos2)` | `4` | `rechazado` |
| `dos.mergeWith(cuatro)` | `rechazado` | `4` |

**Lectura:** el mutante fusiona un `2` con un `4`, genera un `Cell(4)` válido y el assert del constructor pasa. La aserción no relaciona el resultado de la fusión con las celdas que se fusionan. **No mata al mutante** → falso negativo.

**Aserción propuesta para la iteración 3** (postcondición en `mergeWith`, en una sola línea y sin llamar a `canMergeWith`):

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

**Aserciones evaluadas (constructor de la iteración 1 + `mergeWith` de la iteración 2)**

```java
// Constructor
assert this.value == 0 || (this.value >= 2 && (this.value & (this.value - 1)) == 0);

// mergeWith
assert (cellnew.value == this.value*2 && cellnew.value == other.value*2);
```

**Corrida:** falso negativo confirmado (`fn1`).

**Contraejemplo**

Mutante (`canMergeWith`: se eliminó el `if` de celdas vacías):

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

Test:

```java
Cell empty1 = Cell.EMPTY;
Cell empty2 = Cell.EMPTY;
System.out.println(empty1.canMergeWith(empty2));
try {
    Cell merged = empty1.mergeWith(empty2);
    System.out.println(merged + " / " + merged.getValue());
} catch (IllegalArgumentException e) {
    System.out.println("rechazado");
}
```

| | `EMPTY.canMergeWith(EMPTY)` | `EMPTY.mergeWith(EMPTY)` |
|---|---|---|
| Original | `false` | `rechazado` |
| Mutante | `true` | `. / 0` |

**Lectura:** con el mutante, dos celdas vacías pasan a poder fusionarse (`0 == 0`). La aserción de la iteración 2 se sigue cumpliendo (`0 == 0*2` y `0 == 0*2`), por eso no lo detecta. **No mata al mutante** → falso negativo.

**Aserción propuesta para la iteración 4**

```java
Cell cellnew = new Cell(this.value * 2);
assert (cellnew.value == this.value*2 && cellnew.value == other.value*2 && cellnew.value != 0);
return cellnew;
```

---

### Iteración 4 — Sin contraejemplos

**Aserciones evaluadas (las dos finales)**

```java
// Constructor
assert this.value == 0 || (this.value >= 2 && (this.value & (this.value - 1)) == 0);

// mergeWith
assert (cellnew.value == this.value*2 && cellnew.value == other.value*2 && cellnew.value != 0);
```

**Corrida:** la herramienta no confirmó ningún falso positivo ni ningún falso negativo en los intentos realizados.

**Resultado:** aceptamos las aserciones y terminamos el proceso.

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
