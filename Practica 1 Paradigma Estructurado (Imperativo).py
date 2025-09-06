def main():
    n = int(input("Ingrese el tamaño de la matriz (N): "))
    
    # Crear matriz de NxN llena de ceros
    matriz = [[0] * n for _ in range(n)]
    
    # Asignar unos en la diagonal principal
    for i in range(n):
        matriz[i][i] = 1
    
    # Imprimir matriz recorriendo cada elemento
    print("\nMatriz resultante:")
    for i in range(n):
        for j in range(n):
            print(matriz[i][j], end=" ")
        print()  # Salto de línea después de cada fila

if __name__ == "__main__":
    main()
    
