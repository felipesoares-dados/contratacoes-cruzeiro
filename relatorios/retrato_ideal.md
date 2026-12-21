# Retrato do jogador ideal (com o veredito do Felipe, 17/12/2026)

Contratações do Cruzeiro desde 29/04/2024 (34 jogadores). Fonte dos números: ogol.com.br. Tabelas completas em `retrato_ideal.xlsx`.

**Critério de sucesso:** o "Seu veredito" do Felipe. Sucesso (5), Meio-termo (10), Fracasso (10) e Ainda cedo (9, fora das comparações). O Zé Lucas passou de Sucesso para Ainda cedo por decisão do Felipe (18 anos, 4,5 meses de clube).

## Quem ficou em cada grupo
- **Sucesso:** Kaio Jorge, Jonathan Jesus, Christian, Fabrício Bruno e Keny Arroyo.
- **Meio-termo:** Cássio, Matheus Henrique, Bolasie, Gabriel Barbosa, Fagner, Wanderson, Ryan Guilherme, Kauã Moraes, Gerson e Bruno Rodrigues.
- **Fracasso:** Lautaro Díaz, Walace, Peralta, Rodriguinho, Dudu, Eduardo, Marquinhos, Gamarra, Matheus Cunha e Chico da Costa.
- **Ainda cedo:** Zé Lucas, Sinisterra, Neyser, Rojas, Pec, Luciano Rodríguez, Wesley, João Costa e Matías Viña.

## O retrato de quem deu certo
| | Sucesso (5) | Meio-termo (10) | Fracasso (10) |
|---|---|---|---|
| Idade na chegada (mediana) | 22,4 | 28,8 | 25,4 |
| Compra paga (não empréstimo nem livre) | 100% | 50% | 60% |
| Valor pago, mediana (M €) | 7,0 | 2,0 | 3,0 |
| Estrangeiros | 20% | 10% | 30% |
| Vieram do exterior | 40% | 20% | 50% |
| Atacantes | 40% | 40% | 50% |
| Minutos nos 2 anos antes (mediana) | 4.763 | 5.194 | 3.641 |
| Nota média antes (mediana) | 7,06 | 6,89 | 6,94 |
| Sobrevive à troca de técnico | 100% | 57% | 17% |
| Resultado financeiro, mediana (M €) | +5,6 | +0,6 | −0,75 |

**Em uma frase:** o jogador que deu certo para o Felipe foi comprado (5 de 5), é jovem (4 de 5 com até 24 anos), brasileiro (4 de 5) e deu retorno financeiro.

## O que mudou em relação ao retrato provisório
O retrato provisório (baseado só no uso pelo técnico) dizia: brasileiro, 22 a 30 anos, muita rodagem e não atacante. Com o veredito, mudou:
- **Experiência deixou de separar o sucesso.** Os veteranos com mais minutos antes (Cássio, Gerson, Fagner, Gabriel Barbosa) ficaram no Meio-termo. Muita rodagem garante uso, mas não o sucesso, que no critério do Felipe inclui projeção e retorno financeiro.
- **Juventude e compra paga passaram a pesar.** Os 5 sucessos são compras. Entre os 9 comparáveis que vieram de empréstimo ou como livres, nenhum é Sucesso.
- **Atacante não é o grande problema.** Aparecem em 40% dos sucessos e do Meio-termo e em 50% dos fracassos.
- **Ainda vale:** sobreviver à troca de técnico (100% dos sucessos contra 17% dos fracassos) e o resultado financeiro.

## Regras testadas, com cuidado
| Regra | Cumprem | Sucesso | Fracasso |
|---|---|---|---|
| Compra paga + idade até 24 anos | 9 | 4 | 3 |
| Nota média antes de 7,0 ou mais | 6 | 3 | 1 |
| Brasileiro | 20 | 4 | 7 |

- **Comprado e jovem é aposta, não garantia.** Dos 9 que cumprem as duas condições, 4 deram certo, 3 foram fracassos (Marquinhos, Rodriguinho e Peralta) e 2 ficaram no Meio-termo (Kauã e Ryan). Fora dessas condições, só 1 de 16 deu certo (Fabrício Bruno).
- **Nota alta antes:** 3 dos 5 sucessos tinham nota média de 7,0 ou mais antes de chegar, e só 1 dos 10 fracassos.
- A regra "brasileiro" não separa: 7 dos 10 fracassos também são brasileiros.

## Onde o retrato erra
- **Fabrício Bruno** é Sucesso com 28,9 anos e não encaixa no critério de juventude.
- **Marquinhos, Rodriguinho e Peralta** cumprem o perfil jovem e comprado e foram fracassos.
- **Cássio e Gerson** são os mais usados e ficaram no Meio-termo. O uso não conta a história toda.
- **Zé Lucas** cumpre os 3 critérios do retrato (comprado, até 24 anos e brasileiro), mas é Ainda cedo. É o primeiro teste do retrato.

## Como ler isto
- A amostra é pequena: 25 jogadores comparáveis, 5 sucessos. É retrato descritivo, não previsão. As regras vieram dos mesmos jogadores que descrevem.
- O "antes" mistura ligas diferentes. Valor pago só existe para compras com preço informado, e o resultado financeiro é estimado pelo ogol.
- Os 9 "Ainda cedo" ficam de fora. A aba "Jogadores" mostra quantos critérios do retrato cada um cumpre (comprado, até 24 anos e brasileiro).
- As observações qualitativas do Felipe (falhas do Cássio e do Gamarra, pré-temporada do Wesley, salário do Viña, atitude do Dudu) estão em `dados/manuais/observacoes_qualitativas.csv` e ainda não entram nos números.

## Próximos passos
1. Camada de **ritmo** (tendência de cada jogador contra ele mesmo, com as observações qualitativas padronizadas).
2. Conferir os itens da aba "Para conferir" que mudam números.
3. Aplicar o retrato a contratações futuras (lista de alvos) com a mesma checagem dos 3 critérios.
