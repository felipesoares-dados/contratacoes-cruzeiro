# Métricas intermediárias para avaliar as contratações do Cruzeiro

Ideia: o seu veredito (sucesso, meio-termo, fracasso) é a nota final. Estas métricas existem para **explicar** o veredito e para
separar três casos que o veredito sozinho mistura: o jogador que a torcida não ama mas o treinador usa, o que rende bem e
quase não joga, e o que custou caro e não voltou o dinheiro.

Fonte principal: ogol.com.br (o robots.txt permite; a Transfermarkt bloqueia o Claude e outros robôs de IA, então ela fica de fora).
Cada métrica diz de onde vem e se já está coletada.

## 1. Confiança do treinador (quanto o jogador é usado)

| Métrica | Como medir | Situação |
|---|---|---|
| Presença | jogos do jogador pelo Cruzeiro ÷ jogos do Cruzeiro desde a chegada | pode ser calculada: faltam os jogos do clube por temporada |
| Titularidade | % dos jogos em que começou | falta coletar (ogol, jogo a jogo) |
| Minutos por jogo | minutos ÷ jogos | falta coletar (ogol, jogo a jogo) |
| Sobrevive à troca de técnico | foi usado por 2 ou mais treinadores diferentes | falta cruzar com o período de cada treinador |
| Papel | titular absoluto, rodízio, reserva, fora da lista | derivado das anteriores |

É a métrica que responde "o treinador usa, mesmo sem cair na graça da torcida".

## 2. Rendimento em campo

| Posição | Métricas |
|---|---|
| Atacantes e meias | gols + assistências por 90 minutos; nota média do ogol por jogo |
| Defensores | gols sofridos por jogo com ele em campo; jogos sem sofrer gol; nota média |
| Goleiros | gols sofridos por jogo; jogos sem sofrer gol |

Compara com a média da posição no próprio elenco. Comparar com a média da Série A depende de outra fonte (ver abaixo).

## 3. Impacto coletivo (com e sem o jogador)

Pontos por jogo do Cruzeiro com o jogador em campo contra sem ele, separando casa e fora. Só vale com pelo menos 10 jogos de cada lado;
abaixo disso o número é ruído e fica marcado como "amostra pequena".

## 4. Retorno financeiro

| Métrica | Como medir |
|---|---|
| Valor pago | ogol (estimativa; livre e empréstimo ficam sem valor) |
| Valor de mercado hoje ÷ valor pago | ogol (página de valor de mercado) |
| Resultado da venda | valor de saída − valor de entrada, quando já foi vendido |
| Custo por jogo útil | valor pago ÷ jogos como titular |

Atenção: valor de mercado é opinião, não caixa. Serve de termômetro, não de balanço.

## 5. Permanência

Ainda no clube? Foi emprestado, devolvido ou vendido? Quantas temporadas ficou? Foi comprado depois de um empréstimo (Fagner,
Sinisterra e Villalba são casos de "efetivação": o clube decidiu ficar com ele)?

## 6. Percepção da torcida

Fica **só com você**: a coluna "Seu veredito" e "Sua observação" da planilha. Não vou tentar medir humor de torcida em rede social; seria
ruído e mistura outra fonte sem validação.

## Como isso vira o "perfil ideal"

Variáveis de entrada (o que se sabia na chegada): posição, idade, nacionalidade, de onde veio (clube e liga), tipo (compra, empréstimo,
livre), valor pago, quantos jogos tinha feito nas duas últimas temporadas, gols e assistências por jogo antes, janela (início ou meio do ano).

Alvo: o seu veredito, mais os índices acima.

**Limite honesto:** são 35 contratações na gestão (49 com a referência anterior). Com tão poucos casos, aprendizado de máquina
de verdade não se sustenta: um modelo com 10 variáveis decora a amostra. O que dá para fazer com segurança:

1. Tabelas e gráficos que comparam sucessos e fracassos por posição, idade, origem e tipo.
2. Um "retrato" do jogador que mais deu certo (faixa de idade, origem, tipo), apresentado como descrição, não como previsão.
3. Se quiser testar um modelo, só como exploração: regressão logística com poucas variáveis e validação deixando um jogador de fora por vez, avisando que o resultado é frágil.

## Outras fontes (só com a sua autorização)

- Sofascore e FotMob: têm nota e estatística avançada por jogo, mas os termos de uso costumam proibir coleta automática. Posso conferir os termos antes.
- FBref: dados avançados (xG, passes) para a Série A; bloqueia robôs.
- Se preferir, você pode exportar à mão dos apps o que achar mais útil e eu leio os arquivos.
