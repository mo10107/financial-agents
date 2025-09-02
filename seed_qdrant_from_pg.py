import os
import json
import hashlib
from typing import Any, Dict, List, Tuple

import psycopg2
from psycopg2.extras import Json, RealDictCursor

from qdrant_client import QdrantClient
from qdrant_client.http.models import VectorParams, Distance, PointStruct

PG_CFG = dict(
    dbname=os.getenv("PG_DB", "adk"),
    user=os.getenv("PG_USER", "postgres"),
    password=os.getenv("PG_PASS", "minirag"),
    host=os.getenv("PG_HOST", "127.0.0.1"),
    port=int(os.getenv("PG_PORT", "5432")),
)

QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))

COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "my_collection")
VECTOR_SIZE = int(os.getenv("QDRANT_VECTOR_SIZE", "384")) 
DISTANCE = Distance.COSINE


USE_EXTERNAL_ENCODER = int(os.getenv("USE_EXTERNAL_ENCODER", "0")) == 1

_model = None

def _load_encoder():
    global _model
    if USE_EXTERNAL_ENCODER:
        from .task_app.qdrant_module import model  
        _model = model
        return

    from sentence_transformers import SentenceTransformer
    _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2") 

def _ensure_size(vec: List[float], size: int) -> List[float]:
    """Pad with zeros or truncate to exactly `size` dims (keeps demo compatible with 512-size collection)."""
    if len(vec) == size:
        return vec
    if len(vec) > size:
        return vec[:size]
    return vec + [0.0] * (size - len(vec))

def embed(texts: List[str]) -> List[List[float]]:
    if _model is None:
        _load_encoder()
    vecs = _model.encode(texts, show_progress_bar=False).tolist()
    return [_ensure_size(v, VECTOR_SIZE) for v in vecs]

def _flatten_list(val) -> str:
    if val is None:
        return ""
    if isinstance(val, list):
        return ", ".join(map(str, val))
    return str(val)

def product_row_to_doc(row: Dict[str, Any]) -> str:
    """
    Turn one product row into a retrieval-friendly text.
    """
    rules = row.get("eligibility_rules") or {}
    regs = row.get("regulatory_constraints") or {}
    risk = row.get("risk_policies") or {}
    notes = row.get("notes") or ""

    return (
        f"PRODUCT {row.get('product_id')} | {row.get('product_name')}. "
        f"Eligibility: min_age {rules.get('min_age')}, "
        f"min_credit_score {rules.get('min_credit_score')}, "
        f"income_bracket {_flatten_list(rules.get('income_bracket'))}. "
        f"Regulatory restricted_countries: {_flatten_list(regs.get('restricted_countries'))}. "
        f"Risk policies: disallow_risk_flags {_flatten_list(risk.get('disallow_risk_flags'))}, "
        f"require_kyc_verified {risk.get('require_kyc_verified')}. "
        f"Notes: {notes}"
    )

def stable_point_id(product_id: str) -> int:
    """Stable integer id from product_id (fits Qdrant int IDs)."""
    h = hashlib.sha256(product_id.encode("utf-8")).hexdigest()
    return int(h[:16], 16)

# -------------------- Postgres --------------------
def fetch_products() -> List[Dict[str, Any]]:
    sql = """
        SELECT product_id, product_name, eligibility_rules, regulatory_constraints,
               risk_policies, notes, meta
        FROM products
        ORDER BY product_id;
    """
    with psycopg2.connect(**PG_CFG) as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql)
        rows = cur.fetchall()
        # Convert JSONB to Python dicts if needed
        for r in rows:
            for k in ("eligibility_rules", "regulatory_constraints", "risk_policies", "meta"):
                v = r.get(k)
                if isinstance(v, str):
                    try:
                        r[k] = json.loads(v)
                    except Exception:
                        pass
        return rows

# -------------------- Qdrant --------------------
def ensure_collection(client: QdrantClient):
    exists = client.collection_exists(COLLECTION_NAME)
    if not exists:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=DISTANCE),
        )
        print(f"Created collection '{COLLECTION_NAME}' (size={VECTOR_SIZE}, distance={DISTANCE}).")
    else:
        print(f"Collection '{COLLECTION_NAME}' already exists.")

def upsert_products(client: QdrantClient, products: List[Dict[str, Any]]):
    if not products:
        print("No products found to upsert.")
        return

    docs = [product_row_to_doc(p) for p in products]
    vecs = embed(docs)

    points: List[PointStruct] = []
    for p, v, doc in zip(products, vecs, docs):
        pid = p["product_id"]
        points.append(
            PointStruct(
                id=stable_point_id(pid),
                vector=v,
                payload={
                    "type": "product",
                    "product_id": pid,
                    "product_name": p.get("product_name"),
                    "eligibility_rules": p.get("eligibility_rules"),
                    "regulatory_constraints": p.get("regulatory_constraints"),
                    "risk_policies": p.get("risk_policies"),
                    "notes": p.get("notes"),
                    "meta": p.get("meta"),
                    "doc": doc,
                    "source": "postgres.products",
                },
            )
        )

    client.upsert(collection_name=COLLECTION_NAME, points=points)
    print(f"Upserted {len(points)} products into '{COLLECTION_NAME}'.")

def main():
    products = fetch_products()
    print(f"Fetched {len(products)} products from Postgres.")

    client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
    ensure_collection(client)

    upsert_products(client, products)

if __name__ == "__main__":
    main()
