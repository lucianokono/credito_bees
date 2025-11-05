import os
import time
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI

from src.core.modelos import Estado, Pedido, Decisao
from src.core.logger import obter_logger
from src.agents.analisador import AgenteAnalisador
from src.agents.avaliador import AgenteAvaliador
from src.agents.decisor import AgenteDecisor
from src.tools.tools import FerramentaBuscaSimilar


logger = obter_logger(__name__)


class Orquestrador:
    def __init__(
        self,
        chave_openai: str,
        url_redis: str = os.getenv("REDIS_URL"),
        url_qdrant: str = os.getenv("QDRANT_URL")
    ):
        self.chave_openai = chave_openai
        
        self.llm = ChatOpenAI(
            model="gpt-4-turbo-preview",
            temperature=0.1,
            openai_api_key=chave_openai,
            organization=os.getenv("OPENAI_ORG_ID")
                    )
        
        self.busca_similar = FerramentaBuscaSimilar(url_qdrant)
        
        self.grafo = self._montar_grafo()
        
        self.tempo_ultima_exec = 0.0
        
        logger.info("orquestrador_iniciado")
    
    def _montar_grafo(self):
        workflow = StateGraph(Estado)
        
        analisador = AgenteAnalisador(llm=self.llm)
        
        avaliador = AgenteAvaliador(
            llm=self.llm,
            ferramentas=[self.busca_similar]
        )
        
        decisor = AgenteDecisor(llm=self.llm)
        
        workflow.add_node("analisador", analisador.processar)
        workflow.add_node("avaliador", avaliador.processar)
        workflow.add_node("decisor", decisor.processar)
        
        workflow.set_entry_point("analisador")
        workflow.add_edge("analisador", "avaliador")
        workflow.add_edge("avaliador", "decisor")
        workflow.add_edge("decisor", END)
        
        return workflow.compile()
    
    async def avaliar(self, pedido: Pedido):
        inicio = time.time()
        
        logger.info(f"avaliacao_start - pedido_id={pedido.id}, valor={pedido.valor}")
        
        estado = Estado(
            pedido=pedido,
            cliente=None,
            raciocinios=[],
            dados={}
        )
        
        try:
            estado_final = await self.grafo.ainvoke(estado)
            
            if isinstance(estado_final, dict):
                estado_final = Estado(
                    pedido=estado_final.get("pedido"),
                    cliente=estado_final.get("cliente"),
                    raciocinios=estado_final.get("raciocinios", []),
                    dados=estado_final.get("dados", {}),
                    decisao=estado_final.get("decisao"),
                    proximo_agente=estado_final.get("proximo_agente"),
                    erro=estado_final.get("erro")
                )
            
            self.tempo_ultima_exec = (time.time() - inicio) * 1000
            
            decisao_tipo = estado_final.decisao.tipo if estado_final.decisao else "erro"
            logger.info(f"avaliacao_ok - pedido_id={pedido.id}, decisao={decisao_tipo}, tempo_ms={self.tempo_ultima_exec:.2f}")
            
            return estado_final.decisao
            
        except Exception as e:
            logger.error(
                "avaliacao_erro",
                pedido_id=pedido.id,
                erro=str(e)
            )
            
            return Decisao(
                pedido_id=pedido.id,
                tipo="analise_manual",
                aprovado=False,
                valor_aprovado=0,
                risco="desconhecido",
                explicacao=f"Erro no sistema: {str(e)}",
                raciocinios=[]
            )
    
    async def cleanup(self):
        logger.info("encerrando")


def avaliar_sync(cliente_id: str, valor: float, motivo: str = ""):
    import asyncio
    import os
    
    orq = Orquestrador(chave_openai=os.getenv("OPENAI_API_KEY"))
    
    pedido = Pedido(
        id=f"test_{cliente_id}",
        cliente_id=cliente_id,
        valor=valor,
        motivo=motivo
    )
    
    return asyncio.run(orq.avaliar(pedido))
