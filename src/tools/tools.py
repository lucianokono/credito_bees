from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from typing import List, Dict, Any, Optional
import os


class FerramentaBuscaSimilar:
    COLLECTION_NAME = "casos_credito"
    EMBEDDING_DIM = 1536 
    
    def __init__(self, url_qdrant: str = os.getenv("QDRANT_URL"), api_key: Optional[str] = None):
        self.url = url_qdrant
        self.name = "busca_similar"
        
        try:
            self.client = QdrantClient(url=url_qdrant)
            self.conectado = self._verificar_conexao()
            
            if self.conectado:
                self._criar_collection_se_nao_existir()
        except Exception as e:
            print(f"Erro ao conectar no qdrant: {e}")
            self.conectado = False
    
    def _verificar_conexao(self) -> bool:
        try:
            self.client.get_collections()
            return True
        except Exception:
            return False
    
    def _criar_collection_se_nao_existir(self):
        try:
            collections = self.client.get_collections()
            collection_names = [c.name for c in collections.collections]
            
            if self.COLLECTION_NAME not in collection_names:
                self.client.create_collection(
                    collection_name=self.COLLECTION_NAME,
                    vectors_config=VectorParams(
                        size=self.EMBEDDING_DIM,
                        distance=Distance.COSINE
                    )
                )
                print(f"Collection '{self.COLLECTION_NAME}' criada com sucesso")
        except Exception as e:
            print(f"Erro ao criar collection: {e}")
    
    def _gerar_embedding(self, texto: str) -> List[float]:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            
            response = client.embeddings.create(
                model="text-embedding-3-small",
                input=texto
            )
            
            return response.data[0].embedding
        except Exception as e:
            print(f"Erro ao gerar embedding: {e}")
            return [0.0] * self.EMBEDDING_DIM
    
    def _criar_texto_consulta(self, params: Dict[str, Any]) -> str:
        pontualidade = params.get("pontualidade", 0.5)
        valor = params.get("valor", 0)
        
        if valor < 1000:
            categoria_valor = "pequeno"
        elif valor < 5000:
            categoria_valor = "medio"
        else:
            categoria_valor = "grande"
        
        if pontualidade >= 0.9:
            categoria_pontualidade = "excelente"
        elif pontualidade >= 0.7:
            categoria_pontualidade = "boa"
        elif pontualidade >= 0.5:
            categoria_pontualidade = "media"
        else:
            categoria_pontualidade = "baixa"
        
        texto = (
            f"Pedido de credito de valor {categoria_valor} "
            f"(R$ {valor:.2f}). "
            f"Cliente com pontualidade {categoria_pontualidade} "
            f"({pontualidade:.1%})."
        )
        
        return texto
    
    def invocar(self, params: Dict[str, Any], limit: int = 5) -> List[Dict[str, Any]]:
        if not self.conectado:
            return self._gerar_casos_mock(params.get("pontualidade", 0.5))
        
        try:
            texto_consulta = self._criar_texto_consulta(params)
            query_vector = self._gerar_embedding(texto_consulta)
            
            search_results = self.client.search(
                collection_name=self.COLLECTION_NAME,
                query_vector=query_vector,
                limit=limit
            )
            
            casos = []
            for result in search_results:
                casos.append({
                    "case_id": str(result.payload.get("case_id", "unknown")),
                    "similarity": float(result.score),
                    "outcome": result.payload.get("outcome", "desconhecido"),
                    "amount": result.payload.get("amount", 0),
                    "cliente_id": result.payload.get("cliente_id", ""),
                    "pontualidade": result.payload.get("pontualidade", 0.5)
                })
            
            return casos
            
        except Exception as e:
            print(f"Erro ao buscar no Qdrant: {e}")
            return self._gerar_casos_mock(params.get("pontualidade", 0.5))
    
    def adicionar_caso(self, caso: Dict[str, Any]) -> bool:
        if not self.conectado:
            return False
        
        try:
            texto = self._criar_texto_consulta({
                "pontualidade": caso.get("pontualidade", 0.5),
                "valor": caso.get("valor", 0)
            })
            embedding = self._gerar_embedding(texto)
            
            point = PointStruct(
                id=int(caso.get("case_id", "0").split("_")[-1]) if "_" in str(caso.get("case_id", "0")) else hash(caso.get("case_id", "0")) % (2**63),
                vector=embedding,
                payload={
                    "case_id": caso.get("case_id", ""),
                    "cliente_id": caso.get("cliente_id", ""),
                    "pontualidade": caso.get("pontualidade", 0.5),
                    "valor": caso.get("valor", 0),
                    "amount": caso.get("valor", 0),
                    "outcome": caso.get("outcome", "unknown")
                }
            )
            
            self.client.upsert(
                collection_name=self.COLLECTION_NAME,
                points=[point]
            )
            
            return True
            
        except Exception as e:
            print(f"Erro ao adicionar caso no Qdrant: {e}")
            return False
    
    def _gerar_casos_mock(self, pontualidade: float) -> List[Dict[str, Any]]:
        casos = []
        
        for i in range(5):
            outcome = "paid" if pontualidade > 0.7 else "default"
            
            casos.append({
                "case_id": f"case_{i}",
                "similarity": 0.9 - (i * 0.1),
                "outcome": outcome,
                "amount": 1000 + (i * 200),
                "cliente_id": f"cliente_{i}",
                "pontualidade": pontualidade
            })
        
        return casos
