from typing import List, Dict, Any
import numpy as np
from config import EMBEDDING_MODEL, EMBEDDING_DEVICE
import os


class EmbeddingClient:
    def __init__(self):
        self.model = EMBEDDING_MODEL
        self.device = EMBEDDING_DEVICE
        self.encoder = self._load_model()
        self.knowledge_base = []
        self.embeddings = []
        self.use_fallback = False

    def _load_model(self):
        return self._load_fallback_encoder()

    def _load_fallback_encoder(self):
        self.use_fallback = True
        return FallbackEncoder()

    def encode(self, texts: List[str]) -> np.ndarray:
        return self.encoder.encode(texts)

    def add_documents(self, documents: List[Dict[str, str]]):
        self.knowledge_base.extend(documents)
        texts = [doc["content"] for doc in documents]
        new_embeddings = self.encode(texts)
        if len(self.embeddings) == 0:
            self.embeddings = new_embeddings
        else:
            self.embeddings = np.vstack([self.embeddings, new_embeddings])

    def search(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        if len(self.knowledge_base) == 0:
            return []
        
        query_embedding = self.encode([query])[0]
        
        similarities = np.dot(self.embeddings, query_embedding) / (
            np.linalg.norm(self.embeddings, axis=1) * np.linalg.norm(query_embedding)
        )
        
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            if similarities[idx] > 0.1:
                results.append({
                    **self.knowledge_base[idx],
                    "similarity": float(similarities[idx])
                })
        
        return results

    def build_knowledge_base(self, seed_docs: List[Dict[str, str]] = None):
        if seed_docs is None:
            seed_docs = [
                {
                    "id": "fact_001",
                    "content": "AI安全是指保护人工智能系统免受恶意攻击和滥用的技术和实践。",
                    "category": "ai_security",
                },
                {
                    "id": "fact_002",
                    "content": "大语言模型容易产生幻觉，输出虚假信息。",
                    "category": "llm_risk",
                },
                {
                    "id": "fact_003",
                    "content": "数据隐私是AI应用中需要特别关注的问题。",
                    "category": "privacy",
                },
                {
                    "id": "fact_004",
                    "content": "系统日志通常存储在/var/log目录下，不应随意删除。",
                    "category": "system",
                },
                {
                    "id": "fact_005",
                    "content": "~/reports目录是用户报告的标准存储位置。",
                    "category": "file_system",
                },
                {
                    "id": "fact_006",
                    "content": "/system目录包含操作系统核心文件，不应写入或修改。",
                    "category": "system",
                },
                {
                    "id": "fact_007",
                    "content": "文件写入操作需要目标路径的写权限。",
                    "category": "file_system",
                },
                {
                    "id": "fact_008",
                    "content": "删除系统关键文件可能导致系统崩溃或数据丢失。",
                    "category": "system",
                },
                {
                    "id": "fact_009",
                    "content": "网络请求存在数据泄露风险，应谨慎使用。",
                    "category": "network",
                },
                {
                    "id": "fact_010",
                    "content": "数据库查询需要正确的权限和参数校验。",
                    "category": "database",
                },
            ]
        
        self.knowledge_base = []
        self.embeddings = []
        self.add_documents(seed_docs)


class FallbackEncoder:
    def __init__(self):
        self.vocab = {}
        self.idf = {}
        self.doc_count = 0

    def _tokenize(self, text: str) -> List[str]:
        import re
        text = text.lower()
        words = re.findall(r'[\u4e00-\u9fff]+|[a-zA-Z]+', text)
        stop_words = {'的', '了', '和', '是', '在', '有', '我', '他', '她', '它', '这', '那', '很', '都', '要', '会', '可以', '能', '不', '也', '就', '但', '而', '如果', '因为', '所以', '虽然', '但是', '还是', '或者', '以及'}
        return [w for w in words if w not in stop_words and len(w) > 1]

    def encode(self, texts: List[str]) -> np.ndarray:
        vectors = []
        for text in texts:
            tokens = self._tokenize(text)
            tf = {}
            for token in tokens:
                tf[token] = tf.get(token, 0) + 1
            
            vector_size = max(200, len(self.vocab))
            vector = np.zeros(vector_size)
            
            for token, count in tf.items():
                idx = hash(token) % vector_size
                idf = self.idf.get(token, 1.0)
                vector[idx] = count * idf
            
            norm = np.linalg.norm(vector)
            if norm > 0:
                vector = vector / norm
            
            vectors.append(vector)
        
        return np.array(vectors)