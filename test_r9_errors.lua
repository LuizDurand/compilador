function soma(x number, y number) number
  return x + y
end

local a number = 1

-- errado: quantidade de argumentos
soma(1)

-- errado: tipo de argumento
soma(a, "x")

-- errado: função inexistente
nao_existe(1)

-- errado: variável fora de escopo
function foo() number
  do
    local b number = 2
  end
  return b
end
