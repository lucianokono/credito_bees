from abc import ABC, abstractmethod
from src.core.logger import obter_logger


class AgenteBase(ABC):
    def __init__(self, nome, llm, ferramentas=None):
        self.nome = nome
        self.llm = llm
        self.ferramentas = ferramentas or []
        self.logger = obter_logger(nome)
    
    async def processar(self, estado):
        try:
            self.logger.info(f"{self.nome} processando...")
            return await self.executar(estado)
        except Exception as e:
            self.logger.error(f"erro em {self.nome}: {e}")
            estado.erro = f"{self.nome} falhou: {str(e)}"
            return estado
    
    @abstractmethod
    async def executar(self, estado):
        pass
    
    def _pegar_tool(self, nome):
        for t in self.ferramentas:
            if nome in t.name.lower():
                return t
        return None
