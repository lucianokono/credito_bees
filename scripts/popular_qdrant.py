import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from src.tools.tools import FerramentaBuscaSimilar
import random

def gerar_casos_exemplo(num_casos: int = 100):
    casos = []
    
    for i in range(num_casos):
        valor = random.uniform(500, 10000)
        
        pontualidade = random.uniform(0.3, 1.0)
        
        outcome_prob = pontualidade * 0.9  # 90% do peso vem da pontualidade
        outcome = "paid" if random.random() < outcome_prob else "default"
        
        casos.append({
            "case_id": f"historico_{i:04d}",
            "cliente_id": f"cliente_{random.randint(1, 50)}",
            "pontualidade": pontualidade,
            "valor": valor,
            "outcome": outcome
        })
    
    return casos


def main():
    print("Conectando ao qdrant...")
    
    ferramenta = FerramentaBuscaSimilar(url_qdrant=os.getenv("QDRANT_URL"))
    
    if not ferramenta.conectado:
        print("Nao foi possivel conectar ao Qdrant!")
        print("Certifique-se de que o Qdrant está rodando:")
        print("docker-compose up -d qdrant")
        return
    
    print("Conectado ao Qdrant")
    print("\nGerando casos de exemplo...")
    casos = gerar_casos_exemplo(num_casos=100)
    print(f"{len(casos)} casos gerados")
    
    print("\nAdicionando casos ao Qdrant...")
    sucesso = 0
    falhas = 0
    
    for i, caso in enumerate(casos, 1):
        if ferramenta.adicionar_caso(caso):
            sucesso += 1
        else:
            falhas += 1
        
        if i % 10 == 0:
            print(f"  Progresso: {i}/{len(casos)} casos processados...")
    
    print(f"\nConcluído!")
    print(f"   Sucesso: {sucesso}")
    print(f"   Falhas: {falhas}")
    
    print("\nTestando buscar...")
    resultado = ferramenta.invocar({
        "cliente_id": "teste",
        "pontualidade": 0.85,
        "valor": 2000.0
    })
    
    print(f"Encontrados {len(resultado)} casos similares")
    for caso in resultado[:3]:
        print(f"   - {caso['case_id']}: similarity={caso['similarity']:.3f}, outcome={caso['outcome']}")


if __name__ == "__main__":
    main()

