import sys

def separa(operacao): # Função que recebe a entrada do terminal e separa ela 
    operandos = ['+', '-']
    numeros = []
    num_s = ''

    for i in operacao: # Percorre toda a string passada no terminal

        if i == ' ': # Se for um espaço, desconsidera e não adciona na lista
            pass

        elif i not in operandos: # Se não identifica uma operação, é um número
            num_s += i

        else: # Caso contrário salva o número e o operando
            numeros.append(num_s)
            numeros.append(i)
            num_s = ''

    numeros.append(num_s)

    return numeros

def soma(lista):
    resultado = int(lista[0]) 
    i = 1
    tamanho = len(lista)

    while i+1 < tamanho:
        if lista[i] == '+':
            resultado += int(lista[i+1])
        else:
            resultado -= int(lista[i+1])

        i += 2

    return resultado

def main():
    operandos = ['+', '-']
    operacao = sys.argv[1]

    lista = separa(operacao)

    if len(lista) < 3:
        raise Exception("Quantidade inválida de argumentos")
    
    else:
        resultado = soma(lista)
        print(resultado)

    return None

if __name__ == "__main__":
    main()