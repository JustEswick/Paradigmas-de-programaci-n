class MatrizDiagonal:                    # Clase para manejar la matriz diagonal
    def __init__(self, n):
        self.n = n
        self.matriz = self._crear_matriz()
    
    def _crear_matriz(self):        # Crear matriz de NxN llena de ceros y asignar unos en la diagonal principal
        matriz = [[0] * self.n for _ in range(self.n)]
        for i in range(self.n):
            matriz[i][i] = 1
        return matriz
    
    def imprimir(self):
        print("\nMatriz resultante:") #Imprime la matriz
        for i in range(self.n):
            for j in range(self.n):
                print(self.matriz[i][j], end=" ")
            print()  # Salto de línea después de cada fila

def main():                 # Función principal
    n = int(input("Ingrese el tamaño de la matriz (N): "))
    matriz_obj = MatrizDiagonal(n)
    matriz_obj.imprimir()

if __name__ == "__main__":
    main()