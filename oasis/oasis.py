import subprocess

JAR = r"lib\randoop-all-4.3.4.jar"

def correr(cell, salida):
    c = subprocess.run(["javac", "-d", salida, "-cp", JAR, cell, r"oasis\PruebaCell.java"],
                       capture_output=True, text=True)
    if c.returncode != 0:
        return "NO_COMPILA", c.stderr
    r = subprocess.run(["java", "-ea", "-cp", salida, "PruebaCell"],
                       capture_output=True, text=True, timeout=10)
    if "AssertionError" in r.stderr:
        return "FALLA_ASSERT", r.stderr
    if r.returncode != 0:
        return "ERROR", r.stderr
    return "OK", r.stdout

original = correr(r"oasis\original\Cell.java", r"oasis\out_original")
mutante = correr(r"oasis\mutante\Cell.java", r"oasis\out_mutante")
print(original, mutante)

if original[0] == "FALLA_ASSERT":
    print("Falso positivo")
elif original[0] == mutante[0] == "OK" and original[1] != mutante[1]:
    print("Falso negativo")
else:
    print("Este intento no demuestra nada")