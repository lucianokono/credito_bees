from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional


@dataclass
class Pagamento:
    valor: float
    vencimento: datetime
    pago_em: Optional[datetime] = None
    atrasou: bool = False
    dias_atraso: int = 0


@dataclass
class Cliente:
    id: str
    nome: str
    cliente_desde: datetime
    limite: float
    total_gasto: float
    pagamentos: List[Pagamento] = field(default_factory=list)
    
    def dias_como_cliente(self) -> int:
        return (datetime.now() - self.cliente_desde).days
    
    def taxa_pontualidade(self) -> float:
        if not self.pagamentos:
            return 0.0
        
        ok = sum(1 for p in self.pagamentos if not p.atrasou)
        return ok / len(self.pagamentos)


@dataclass
class Pedido:
    id: str
    cliente_id: str
    valor: float
    motivo: str = ""
    urgente: bool = False


@dataclass
class Raciocinio:
    agente: str
    observacoes: List[str]
    pontos_positivos: List[str] = field(default_factory=list)
    pontos_negativos: List[str] = field(default_factory=list)
    conclusao: str = ""
    confianca: float = 0.5


@dataclass
class Estado:
    pedido: Pedido
    cliente: Optional[Cliente] = None
    raciocinios: List[Raciocinio] = field(default_factory=list)
    dados: Dict[str, Any] = field(default_factory=dict)
    decisao: Optional['Decisao'] = None
    proximo_agente: Optional[str] = None
    erro: Optional[str] = None


@dataclass
class Decisao:
    pedido_id: str
    tipo: str 
    aprovado: bool
    valor_aprovado: float
    risco: str  
    explicacao: str
    raciocinios: List[Raciocinio] = field(default_factory=list)
    confianca_final: float = 0.5
    
    def explicacao_completa(self) -> str:
        texto = f"{'APROVADO' if self.aprovado else 'NEGADO'}\n\n"
        
        if self.aprovado:
            texto += f"Valor: R$ {self.valor_aprovado:,.2f}\n"
        
        texto += f"Risco: {self.risco.upper()}\n"
        texto += f"Confianca: {self.confianca_final:.0%}\n\n"
        texto += f"Explicacao:\n{self.explicacao}\n\n"
        
        if self.raciocinios:
            texto += "Raciocinio dos agentes:\n"
            for r in self.raciocinios:
                texto += f"\n[{r.agente}] {r.conclusao}\n"
                if r.pontos_positivos:
                    texto += f"  + {', '.join(r.pontos_positivos[:2])}\n"
                if r.pontos_negativos:
                    texto += f"  - {', '.join(r.pontos_negativos[:2])}\n"
        
        return texto
