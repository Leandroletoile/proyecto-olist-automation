"""
Punto de entrada del proyecto.
Uso:  python main.py   -> genera los CSV en output/
"""
import sys
import time

from src.olist_ETL import ErrorValidacion, ejecutar_etl


def main():
    inicio = time.time()
    print("=" * 60)
    print(" ETL Olist: MySQL -> CSV")
    print("=" * 60)
    try:
        ejecutar_etl()
    except ErrorValidacion as e:
        print(f"\n❌ Validacion del grano fallida. No se generan datos fiables.\n   {e}")
        sys.exit(1)
    except FileNotFoundError as e:
        print(f"\n❌ Falta un archivo de consulta: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error inesperado (¿MySQL arrancado? ¿.env correcto?):\n   {e}")
        sys.exit(1)
    print(f"\n✅ ETL completado en {time.time() - inicio:.1f} s. CSV en output/")


if __name__ == "__main__":
    main()