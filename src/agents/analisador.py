from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from src.agents.base import AgenteBase
from src.core.modelos import Estado, Raciocinio

PROMPT_ANALISE = """Voce eh analista de credito do BEES.

Analise o perfil do cliente e me diga se eh confiavel ou nao

CLIENTE:
ID: {cliente_id}
Nome: {nome}
Cliente ha: {cliente_desde} dias
Limite atual: R$ {limite_atual}
Total gasto: R$ {total_gasto}

HISTORICO:
{historico_pagamentos}

PEDIDO:
Valor: R$ {valor_pedido}
Motivo: {motivo}

Me responda em JSON assim:
{{
  "confiabilidade": "alta|media|baixa",
  "observacoes": ["obs1", "obs2", "obs3"],
  "pontos_positivos": ["ponto1", "ponto2"],
  "pontos_negativos": ["negativo1", "negativo2"],
  "recomendacao": "aprovar|revisar|negar",
  "confianca": 0.0-1.0
}}

Seja direto e use os dados que eu passei.
"""


class AgenteAnalisador(AgenteBase):
    def __init__(self, llm, ferramentas=None):
        super().__init__(
            nome="Analisador",
            llm=llm,
            ferramentas=ferramentas or []
        )
        
        self.prompt = ChatPromptTemplate.from_template(PROMPT_ANALISE)
        self.parser = JsonOutputParser()
        self.chain = self.prompt | self.llm | self.parser
    
    async def executar(self, estado: Estado) -> Estado:        
        cliente = await self._buscar_cliente(estado.pedido.cliente_id)
        estado.cliente = cliente
        
        historico_txt = self._formatar_historico(cliente.pagamentos)
        
        self.logger.info(
            "analisando_cliente",
            cliente_id=cliente.id,
            valor_pedido=estado.pedido.valor
        )
        
        resultado = await self.chain.ainvoke({
            "cliente_id": cliente.id,
            "nome": cliente.nome,
            "cliente_desde": cliente.dias_como_cliente(),
            "limite_atual": cliente.limite,
            "total_gasto": cliente.total_gasto,
            "historico_pagamentos": historico_txt,
            "valor_pedido": estado.pedido.valor,
            "motivo": estado.pedido.motivo or "nao informado"
        })
        
        raciocinio = Raciocinio(
            agente="Analisador",
            observacoes=resultado["observacoes"],
            pontos_positivos=resultado["pontos_positivos"],
            pontos_negativos=resultado["pontos_negativos"],
            conclusao=f"Cliente {resultado['confiabilidade']}, recomendo {resultado['recomendacao']}",
            confianca=resultado["confianca"]
        )
        
        estado.raciocinios.append(raciocinio)
        estado.dados["analise_perfil"] = resultado
        
        estado.proximo_agente = "Avaliador"
        
        self.logger.info(
            "analise_ok",
            cliente_id=cliente.id,
            confiabilidade=resultado["confiabilidade"]
        )
        
        return estado
    
    async def _buscar_cliente(self, cliente_id: str):
        """
        Busca dados do cliente
        
        TODO: Mockado
        """
        tool = self._pegar_tool("buscar_cliente")
        if tool:
            return tool.invocar({"cliente_id": cliente_id})
        
        from src.core.modelos import Cliente, Pagamento
        from datetime import datetime, timedelta
        
        return Cliente(
            id=cliente_id,
            nome=f"Cliente {cliente_id}",
            cliente_desde=datetime.now() - timedelta(days=200),
            limite=500.0,
            total_gasto=5000.0,
            pagamentos=[
                Pagamento(
                    valor=500.0,
                    vencimento=datetime.now() - timedelta(days=30*i),
                    pago_em=datetime.now() - timedelta(days=30*i - 2),
                    atrasou=(i == 3)  # atrasou uma vez so
                )
                for i in range(8)
            ]
        )
    
    def _formatar_historico(self, pagamentos) -> str:        
        if not pagamentos:
            return "Sem historico"
        
        linhas = []
        for i, pag in enumerate(pagamentos[:6], 1):
            status = "OK" if not pag.atrasou else f"ATRASOU {pag.dias_atraso}d"
            linhas.append(f"{i}. R$ {pag.valor:.2f} - {status}")
        
        return "\n".join(linhas)
