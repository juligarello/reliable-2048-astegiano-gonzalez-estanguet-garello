import json
import os
import re
import subprocess
import urllib.request
import threading

JAR = r"lib\randoop-all-4.3.4.jar"
ORIGINAL = r"oasis\original\Cell.java"
CARPETA = r"oasis\llm"
MODELO = "nvidia/nemotron-3-ultra-550b-a55b:free"
INTENTOS = 3


# ---------- 1. Consulta al LLM ----------
def preguntar(prompt):
    pedido = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps({
            "model": MODELO,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    resultado = {}

    def pedir():
        try:
            with urllib.request.urlopen(pedido, timeout=60) as r:
                resultado["datos"] = json.load(r)
        except Exception as e:
            resultado["error"] = e

    print("  esperando respuesta...", flush=True)
    hilo = threading.Thread(target=pedir, daemon=True)
    hilo.start()
    hilo.join(120)  # máximo total en segundos

    datos = resultado.get("datos")
    if not datos or "choices" not in datos:
        print("  sin respuesta:", resultado.get("error") or datos or "tardó demasiado")
        return ""
    print("  modelo:", datos["model"])
    return datos["choices"][0]["message"]["content"] or ""


# ---------- 2. Prompts ----------
REGLAS_TEST = """El test es una clase llamada PruebaCell, sin package, que importa
ar.edu.unrc.game2048.Cell y tiene un main. Imprime con System.out.println los
resultados observables. No usa assert ni JUnit. Solo puede atrapar
IllegalArgumentException (imprimiendo "rechazado")."""

PROMPT_FP = """Este programa Java es correcto:

```java
{codigo}
```

Buscá un falso positivo de sus sentencias assert: un uso VÁLIDO de la clase
que haga fallar alguna. {reglas}
Respondé con un único bloque ```java con el test."""

PROMPT_FN = """Este programa Java es correcto:

```java
{codigo}
```

Buscá un falso negativo de sus sentencias assert: creá un mutante (el mismo
archivo con un solo error introducido) que cambie el comportamiento sin que
ningún assert falle. No modifiques las líneas con assert. {reglas}
Respondé con exactamente dos bloques ```java: primero el archivo Cell.java
mutado completo y después el test."""


# ---------- 3. Ejecucion ----------
def guardar(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)


def bloques(respuesta):
    return re.findall(r"```java\s*\n(.*?)```", respuesta, re.DOTALL)


def correr(cell, test, salida):
    c = subprocess.run(
        ["javac", "-encoding", "utf-8", "-d", salida, "-cp", JAR, cell, test],
        capture_output=True, text=True)
    if c.returncode != 0:
        return "NO_COMPILA", c.stderr
    try:
        r = subprocess.run(["java", "-ea", "-cp", salida, "PruebaCell"],
                           capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired:
        return "ERROR", "timeout"
    if "AssertionError" in r.stderr and "(Cell.java:" in r.stderr:
        return "FALLA_ASSERT", r.stderr
    if r.returncode != 0:
        return "ERROR", r.stderr
    return "OK", r.stdout


def asserts(codigo):
    return [l.strip() for l in codigo.splitlines() if l.strip().startswith("assert")]


# ---------- 4. Los dos modos ----------
def buscar_falso_positivo(codigo, n):
    carpeta = rf"{CARPETA}\fp{n}"
    respuesta = preguntar(PROMPT_FP.format(codigo=codigo, reglas=REGLAS_TEST))
    guardar(rf"{carpeta}\respuesta.txt", respuesta)
    b = bloques(respuesta)
    if len(b) != 1 or re.search(r"\bassert\b", b[0]):
        print("  descartado: formato inválido")
        return False
    test = rf"{carpeta}\PruebaCell.java"
    guardar(test, b[0])
    estado, detalle = correr(ORIGINAL, test, rf"{carpeta}\out")
    print("  original:", estado, detalle.strip()[:300])
    return estado == "FALLA_ASSERT"


def buscar_falso_negativo(codigo, n):
    carpeta = rf"{CARPETA}\fn{n}"
    respuesta = preguntar(PROMPT_FN.format(codigo=codigo, reglas=REGLAS_TEST))
    guardar(rf"{carpeta}\respuesta.txt", respuesta)
    b = bloques(respuesta)
    if len(b) != 2 or re.search(r"\bassert\b", b[1]):
        print("  descartado: formato inválido")
        return False
    if asserts(b[0]) != asserts(codigo):
        print("  descartado: el mutante tocó los assert")
        return False
    mutante = rf"{carpeta}\mutante\Cell.java"
    test = rf"{carpeta}\PruebaCell.java"
    guardar(mutante, b[0])
    guardar(test, b[1])
    o = correr(ORIGINAL, test, rf"{carpeta}\out_original")
    m = correr(mutante, test, rf"{carpeta}\out_mutante")
    print("  original:", o[0], o[1].strip()[:300])
    print("  mutante: ", m[0], m[1].strip()[:300])
    return o[0] == m[0] == "OK" and o[1] != m[1]


def main():
    with open(ORIGINAL, encoding="utf-8") as f:
        codigo = f.read()
    for nombre, buscar in [("FALSO POSITIVO", buscar_falso_positivo),
                           ("FALSO NEGATIVO", buscar_falso_negativo)]:
        for n in range(1, INTENTOS + 1):
            print(f"{nombre}, intento {n}")
            if buscar(codigo, n):
                print(f">>> {nombre} confirmado. Revisá {CARPETA} y refiná el assert.")
                return
    print("No se encontraron debilidades en estos intentos.")


if __name__ == "__main__":
    main()