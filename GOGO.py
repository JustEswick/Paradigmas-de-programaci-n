

class MatrizDiagonal:
    def __init__(self, n:int):
        """Clase para manejar la matriz diagonal"""
        self.n = n
        self.matriz = self._crear_matriz()
        
    
    def _crear_matriz(self):
        """Crear matriz de NxN llena de ceros y asignar unos en la diagonal principal"""
        matriz = [[0] * self.n for _ in range(self.n)]
        for i in range(self.n):
            matriz[i][i] = 1
        return matriz

    def __str__(self):
        result:str = ""
        for i in range(self.n):
            for j in range(self.n):
                result += str(self.matriz[i][j]) + " "
            result += "\n"

        return result


    def imprimir(self):
        """Método que imprime la matriz"""
        print("\nMatriz resultante:\n")
        print(self)

def main():
    """Función principal"""
    n = int(input("Ingrese el tamaño de la matriz (N): "))
    matriz_obj = MatrizDiagonal(n)
    matriz_obj.imprimir()


if __name__ == "__main__":
    main()


class numero:

    # Valor real
    valor: int = 5 # 5 + valor = 10

    def __str__(self):
        # Dime que decirle al usuario cuando me pidan el texto
        return "objeto número con un valor 5"

    
num = numero()

print(f"{num=}")
print(f"{num.valor=}")
print(f"{num.__str__()=}")
print(f"{str(num)=}")
# doc string
# tratar de usar typing
# usar def main siempre

# 
# ?
# *
# ! 
# TODO
