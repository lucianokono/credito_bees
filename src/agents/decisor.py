from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from src.agents.base import AgenteBase
from src.core.modelos import Decisao, Raciocinio


PROMPT_DECISAO = """Voce eh o decisor final de credito.

Baseado nas analises dos outros agentes, tome a decisao final.

ANALISE DO PERFIL:
{analise_perfil}

AVALIACAO DE RISCO:
{avaliacao_risco}

PEDIDO:
Cliente: {cliente_id}
Valor: R$ {valor}

Decida: aprovar ou negar?

Responda em JSON:
{{
  "decisao": "aprovar|negar|analise_manual",
  "valor_aprovado": 0.0,
  "justificativa": "explicacao clara",
  "confianca": 0.0-1.0
}}

Se tiver duvida, mande pra analise_manual.
"""


class AgenteDecisor(AgenteBase):
    def __init__(self, llm, ferramentas=None):
        super().__init__(
            nome="Decisor",
            llm=llm,
            ferramentas=ferramentas or []
        )
        
        self.prompt = ChatPromptTemplate.from_template(PROMPT_DECISAO)
        self.parser = JsonOutputParser()
        self.chain = self.prompt | self.llm | self.parser
    
    async def executar(self, estado):        
        analise_perfil = estado.dados.get("analise_perfil", {})
        avaliacao_risco = estado.dados.get("avaliacao_risco", {})
        
        self.logger.info("tomando decisao final...")
        
        resultado = await self.chain.ainvoke({
            "analise_perfil": str(analise_perfil),
            "avaliacao_risco": str(avaliacao_risco),
            "cliente_id": estado.cliente.id,
            "valor": estado.pedido.valor
        })
        raciocinio = Raciocinio(
            agente="Decisor",
            observacoes=["Analisou todas as informacoes disponiveis"],
            conclusao=f"Decisao: {resultado['decisao']}",
            confianca=resultado["confianca"]
        )
        
        estado.raciocinios.append(raciocinio)
        
        decisao = Decisao(
            pedido_id=estado.pedido.id,
            tipo=resultado["decisao"],
            aprovado=(resultado["decisao"] == "aprovar"),
            valor_aprovado=resultado.get("valor_aprovado", 0),
            risco=avaliacao_risco.get("nivel_risco", "desconhecido"),
            explicacao=resultado["justificativa"],
            raciocinios=estado.raciocinios,
            confianca_final=resultado["confianca"]
        )
        
        estado.decisao = decisao
        
        self.logger.info(f"decisao: {decisao.tipo}")
        
        return estado
