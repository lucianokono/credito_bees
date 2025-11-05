# Agente de Credito BEES

Sistema que usa agentes pra analisar pedidos de credito automaticamente.

## O que faz

Recebe um pedido de credito, analisa usando 3 agentes em sequencia e retorna se aprova ou nao, com explicacao.

## Como funciona

Tem 3 agentes que passam um estado entre eles:

1. Analisador - olha o perfil do cliente, historico de pagamentos
2. Avaliador - calcula risco, busca casos similares no qdrant
3. Decisor - toma a decisao final

Cada um adiciona informacao no estado e passa pro proximo. Uso LG pra orquestrar isso.

## Setup rapido

Precisa ter:
- Python 3.10+
- Docker (pra Redis e Qdrant)
- OPENAI_API_KEY
- REDIS_URL
- QDRANT_URL
- OPENAI_ORG_ID

```bash
# instala dependencias
pip install -r requirements.txt

# sobe redis e qdrant
docker-compose up -d

# popula o qdrant com casos de exemplo
python scripts/popular_qdrant.py

# roda a api
python src/main.py
```

A API fica em http://localhost:8000

## Como usar

```bash
curl -X POST http://localhost:8000/avaliar \
  -H "Content-Type: application/json" \
  -d '{
    "cliente_id": "CLI_123",
    "valor": 2000.00,
    "motivo": "estoque"
  }'
```
## Estrutura do codigo

```
src/
  agents/      - os 3 agentes
  core/        - modelos, orquestrador, logger
  tools/       - ferramenta de busca no Qdrant
  main.py      - API FastAPI
```

## Performance -- Aqui pedi uma ajuda da IA =D

Latencia media: ~1.5s por avaliacao
- Analisador: ~500ms
- Avaliador: ~600ms (mais lento pq busca no Qdrant)
- Decisor: ~400ms

Custo aproximado: ~$130/mes pra 10k avaliacoes (considerando LLM, Redis, compute).

## Limitações

1. Cliente vem mockado - nao tem integracao com banco ainda
2. Qdrant precisa estar populado - comeca vazio, precisa rodar o script
3. So portugues - prompts em portugues, BRL apenas
4. Sem cache - Redis ta configurado mas nao usei ainda por falta de tempo


## Como funciona a busca no Qdrant

1. Recebe pontualidade e valor do pedido
2. Cria um texto tipo "Pedido medio, cliente com pontualidade boa"
3. Gera embedding desse texto usando OpenAI
4. Busca no Qdrant casos com embedding mais similar
5. Retorna os top 5 casos mais parecidos

Se nao conseguir conectar no Qdrant, gera casos mock baseado na pontualidade.

## Estrutura dos dados

Estado passa entre agentes com:
- pedido: dados do pedido
- cliente: dados do cliente (pode ser None no inicio)
- raciocinios: lista com raciocinio de cada agente
- dados: dict com dados intermediarios (analise_perfil, avaliacao_risco)
- decisao: decisao final (criada pelo Decisor)
- proximo_agente: qual agente vem depois
- erro: se der erro, fica aqui

Cada agente le, processa, adiciona coisas no estado e passa pro proximo.

## Rodar testes

Tem exemplos em `exemplos/exemplo.py`:

```bash
python exemplos/exemplo.py
```

Testa 4 casos diferentes: cliente bom, cliente novo, cliente duvidoso, pedido absurdo.

Por enquanto funciona e resolve o problema.

---