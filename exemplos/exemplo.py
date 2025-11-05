import asyncio
import os
from datetime import datetime, timedelta

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.core.orquestrador import Orquestrador
from src.core.modelos import Pedido, Cliente, Pagamento


def criar_cliente_bom():
    pagamentos = []
    for i in range(12):
        p = Pagamento(
            valor=500.0,
            vencimento=datetime.now() - timedelta(days=30*i),
            pago_em=datetime.now() - timedelta(days=30*i - 2),
            atrasou=False
        )
        pagamentos.append(p)
    
    return Cliente(
        id="CLI_BOM",
        nome="Bar do Joao",
        cliente_desde=datetime.now() - timedelta(days=365),
        limite=500.0,
        total_gasto=6000.0,
        pagamentos=pagamentos
    )


def criar_cliente_novo():
    p = Pagamento(
        valor=300.0,
        vencimento=datetime.now() - timedelta(days=30),
        pago_em=datetime.now() - timedelta(days=28),
        atrasou=False
    )
    
    return Cliente(
        id="CLI_NOVO",
        nome="Restaurante Novo",
        cliente_desde=datetime.now() - timedelta(days=60),
        limite=300.0,
        total_gasto=300.0,
        pagamentos=[p]
    )


def criar_cliente_duvidoso():
    pagamentos = []
    for i in range(8):
        atrasou = (i in [2, 5])  # atrasou 2x
        p = Pagamento(
            valor=800.0,
            vencimento=datetime.now() - timedelta(days=30*i),
            pago_em=datetime.now() - timedelta(days=30*i - (10 if atrasou else 2)),
            atrasou=atrasou,
            dias_atraso=(10 if atrasou else 0)
        )
        pagamentos.append(p)
    
    return Cliente(
        id="CLI_DUVIDOSO",
        nome="Mercadinho Central",
        cliente_desde=datetime.now() - timedelta(days=240),
        limite=800.0,
        total_gasto=6400.0,
        pagamentos=pagamentos
    )


async def testar_casos():
    
    chave = os.getenv("OPENAI_API_KEY")
    if not chave:
        print("OPENAI_API_KEY nao configurada")
        print("Configure no .env ou export OPENAI_API_KEY=...")
        return
    
    orq = Orquestrador(chave_openai=chave)
    
    print("\n" + "="*60)
    print("TESTANDO AGENTE DE CREDITO")
    print("="*60)
    
    # caso 1: cliente bom
    print("\nCASO 1: Cliente exemplar pedindo R$ 1.500")
    print("-" * 60)
    
    pedido1 = Pedido(
        id="test_1",
        cliente_id="CLI_BOM",
        valor=1500.0,
        motivo="estoque pra copa do mundo"
    )
    
    decisao1 = await orq.avaliar(pedido1)
    print(decisao1.explicacao_completa())
    
    # caso 2: cliente novo
    print("\nCASO 2: Cliente novo pedindo R$ 1.000")
    print("-" * 60)
    
    pedido2 = Pedido(
        id="test_2",
        cliente_id="CLI_NOVO",
        valor=1000.0,
        motivo="expandir negocio"
    )
    
    decisao2 = await orq.avaliar(pedido2)
    print(decisao2.explicacao_completa())
    
    # caso 3: duvidoso
    print("\nCASO 3: Cliente duvidoso pedindo R$ 2.500")
    print("-" * 60)
    
    pedido3 = Pedido(
        id="test_3",
        cliente_id="CLI_DUVIDOSO",
        valor=2500.0,
        motivo="evento especial"
    )
    
    decisao3 = await orq.avaliar(pedido3)
    print(decisao3.explicacao_completa())
    
    # caso 4: pedido absurdo
    print("\nCASO 4: Pedido muito alto (R$ 10.000)")
    print("-" * 60)
    
    pedido4 = Pedido(
        id="test_4",
        cliente_id="CLI_BOM",
        valor=10000.0,
        motivo="abrir filial"
    )
    
    decisao4 = await orq.avaliar(pedido4)
    print(decisao4.explicacao_completa())
    
    print("\n" + "="*60)
    print("TESTES CONCLUIDOS")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(testar_casos())
