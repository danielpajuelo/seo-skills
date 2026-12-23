"""Cuenta palabras separadas por espacios en la entrada estándar."""
import sys


def contar(lineas):
    return sum(len(linea.split()) for linea in lineas)


if __name__ == "__main__":
    print(contar(sys.stdin))
