from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from src.agents.base import AgenteBase
from src.core.modelos import Raciocinio


PROMPT_AVALIACAO = """Voce eh especialista em analise de risco de credito.

PERFIL DO CLIENTE (do agente anterior):
{analise_perfil}

CASOS SIMILARES que encontrei:
{casos_similares}

PEDIDO:
Valor: R$ {valor}
Aumento: {aumento_percentual}x o limite atual

Calcule o risco de default (cliente nao pagar).

Responda em JSON:
{{
  "probabilidade_default": 0.0-1.0,
  "nivel_risco": "baixo|medio|alto",
  "fatores_risco": ["fator1", "fator2"],
  "fatores_protecao": ["fator1", "fator2"],
  "recomendacao": "aprovar|negar|revisar",
  "confianca": 0.0-1.0
}}

Seja criterioso. Base sua analise nos dados.
"""


class AgenteAvaliador(AgenteBase):
    def __init__(self, llm, ferramentas=None):
        super().__init__(
            nome="Avaliador",
            llm=llm,
            ferramentas=ferramentas or []
        )
        
        self.prompt = ChatPromptTemplate.from_template(PROMPT_AVALIACAO)
        self.parser = JsonOutputParser()
        self.chain = self.prompt | self.llm | self.parser
    
    async def executar(self, estado):        
        if estado.cliente is None:
            raise ValueError("Cliente não foi inicializado pelo agente anterior")
        
        analise_perfil = estado.dados.get("analise_perfil", {})
        casos = await self._buscar_similares(estado)
        
        if estado.cliente.limite <= 0:
            aumento = float('inf') if estado.pedido.valor > 0 else 0.0
        else:
            aumento = estado.pedido.valor / estado.cliente.limite
        self.logger.info("calculando risco...")
        
        resultado = await self.chain.ainvoke({
            "analise_perfil": str(analise_perfil),
            "casos_similares": self._formatar_casos(casos),
            "valor": estado.pedido.valor,
            "aumento_percentual": f"{aumento:.1f}" if aumento != float('inf') else "∞"
        })
        
        campos_obrigatorios = ["probabilidade_default", "nivel_risco", "fatores_risco", 
                               "fatores_protecao", "recomendacao", "confianca"]
        for campo in campos_obrigatorios:
            if campo not in resultado:
                raise ValueError(f"Resposta do LLM incompleta: falta campo '{campo}'")
        
        raciocinio = Raciocinio(
            agente="Avaliador",
            observacoes=[
                f"Probabilidade default: {resultado['probabilidade_default']:.1%}",
                f"Analisados {len(casos)} casos similares"
            ],
            pontos_positivos=resultado["fatores_protecao"],
            pontos_negativos=resultado["fatores_risco"],
            conclusao=f"Risco {resultado['nivel_risco']}, recomendo {resultado['recomendacao']}",
            confianca=resultado["confianca"]
        )
        
        estado.raciocinios.append(raciocinio)
        estado.dados["avaliacao_risco"] = resultado
        estado.proximo_agente = "Decisor"
        
        self.logger.info(f"risco calculado: {resultado['nivel_risco']}")
        
        return estado
    
    async def _buscar_similares(self, estado):
        tool = self._pegar_tool("busca_similar")
        
        if not tool:
            return []
        
        resultados = tool.invocar({
            "cliente_id": estado.cliente.id,
            "pontualidade": estado.cliente.taxa_pontualidade(),
            "valor": estado.pedido.valor
        })
        
        return resultados if resultados else []
    
    def _formatar_casos(self, casos):
        if not casos:
            return "Nenhum caso similar encontrado"
        
        linhas = []
        for i, caso in enumerate(casos[:3], 1):
            linhas.append(
                f"{i}. Similaridade {caso.get('similarity', 0):.0%} - "
                f"Resultado: {caso.get('outcome', 'desconhecido')}"
            )
        
        return "\n".join(linhas)
