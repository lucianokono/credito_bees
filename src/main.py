import sys
from pathlib import Path
root_dir = Path(__file__).parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

from src.core.orquestrador import Orquestrador
from src.core.modelos import Pedido
from src.core.logger import setup_logging

setup_logging()

app = FastAPI(title="Agente Credito BEES")

orquestrador = None


@app.on_event("startup")
async def startup():
    global orquestrador
    
    chave = os.getenv("OPENAI_API_KEY")
    if not chave:
        print("⚠️  OPENAI_API_KEY nao configurada!")
        return
    
    orquestrador = Orquestrador(chave_openai=chave)
    print("✅ Orquestrador iniciado")


@app.on_event("shutdown")
async def shutdown():
    if orquestrador:
        await orquestrador.cleanup()


class PedidoRequest(BaseModel):
    cliente_id: str
    valor: float
    motivo: str = ""


@app.get("/")
def root():
    return {
        "status": "ok",
        "service": "agente-credito-bees"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "orquestrador": "ok" if orquestrador else "nao_inicializado"
    }


@app.post("/avaliar")
async def avaliar(req: PedidoRequest):
    if not orquestrador:
        raise HTTPException(500, "Orquestrador nao iniciado")
    
    pedido = Pedido(
        id=f"req_{req.cliente_id}",
        cliente_id=req.cliente_id,
        valor=req.valor,
        motivo=req.motivo
    )
    
    decisao = await orquestrador.avaliar(pedido)
    
    return {
        "pedido_id": decisao.pedido_id,
        "decisao": decisao.tipo,
        "aprovado": decisao.aprovado,
        "valor_aprovado": decisao.valor_aprovado,
        "risco": decisao.risco,
        "explicacao": decisao.explicacao_completa(),
        "confianca": decisao.confianca_final
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
