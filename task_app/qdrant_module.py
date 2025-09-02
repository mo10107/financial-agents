"""
This module provides utility functions to interact with a Qdrant vector database for semantic search.
It includes:
- Initialization of Qdrant client and SentenceTransformer model.
- Functions to ensure vector size compatibility with Qdrant collections.
- Retrieval of vector size from collections.
- Selection of the first existing collection from candidates.
- Querying Qdrant for relevant context snippets based on a text query.

"""

from typing import List, Optional
from functools import lru_cache
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance
from sentence_transformers import SentenceTransformer

from .config import get_settings
from .errors import (
    QdrantModuleError,
    QdrantConnectionError,
    QdrantCollectionError,
    QdrantQueryError
)


@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:
    """
    Creates and returns a QdrantClient instance using configuration settings.

    The client is cached to avoid creating multiple instances.

    Returns:
        QdrantClient: A configured Qdrant client.
    """
    settings = get_settings()
    return QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)


@lru_cache(maxsize=1)
def get_embedding_model():
    """
    Creates and returns a SentenceTransformer model instance.

    The model is cached to avoid loading it multiple times.

    Returns:
        SentenceTransformer: A sentence embedding model.
    """
    return SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")




def ensure_vector_size(vector: List[float], size: int) -> List[float]:
    """
    Pads or truncates a vector to exactly `size` dimensions.

    Args:
        vector (List[float]): The input vector.
        size (int): Desired vector size.

    Returns:
        List[float]: Vector of length `size`.
        
    Raises:
        QdrantModuleError: If vector conversion fails or size is invalid.
    """
    if not isinstance(size, int) or size <= 0:
        raise QdrantModuleError(f"Invalid vector size: {size}. Must be a positive integer.")
        
    try:
        vector = vector.tolist()
    except AttributeError:
        pass
    except Exception as e:
        raise QdrantModuleError(f"Failed to convert vector to list: {e}")
        
    if not isinstance(vector, list):
        raise QdrantModuleError(f"Vector must be a list, got {type(vector).__name__}")
        
    if len(vector) == size:
        return vector
    if len(vector) > size:
        return vector[:size]
    return vector + [0.0] * (size - len(vector))


def get_vector_size(collection_name: str) -> Optional[int]:
    """
    Retrieves the vector size from an existing Qdrant collection.

    Args:
        collection_name (str): Name of the Qdrant collection.

    Returns:
        Optional[int]: Vector size if found, else None.
    """
    try:
        client = get_qdrant_client()
        info = client.get_collection(collection_name=collection_name)
        params = getattr(info, "config", None)
        if params and getattr(params, "params", None):
            vp = params.params.vectors
            if hasattr(vp, "size") and vp.size:
                return int(vp.size)
            if hasattr(vp, "map") and isinstance(vp.map, dict) and vp.map:
                first = next(iter(vp.map.values()))
                if hasattr(first, "size") and first.size:
                    return int(first.size)
    except (AttributeError, TypeError) as e:
        raise QdrantCollectionError(
            f"Failed to parse collection attributes for '{collection_name}': {e}"
        )
    except ConnectionError as e:
        raise QdrantConnectionError(
            f"Connection error while accessing collection '{collection_name}': {e}"
        )
    except Exception as e:
        raise QdrantCollectionError(
            f"Unexpected error accessing collection '{collection_name}': {e}"
        )
    return None


def first_existing_collection(candidates: List[str]) -> Optional[str]:
    """
    Returns the first existing collection from a list of candidates.

    Args:
        candidates (List[str]): List of collection names.

    Returns:
        Optional[str]: Name of the first existing collection, or None.
    """
    client = get_qdrant_client()
    for name in candidates:
        try:
            if client.collection_exists(name):
                return name
        except ConnectionError as e:
            raise QdrantConnectionError(
                f"Connection error while checking existence of collection '{name}': {e}"
            )
        except ValueError as e:
            raise QdrantCollectionError(
                f"Invalid collection name '{name}': {e}"
            )
        except Exception as e:
            raise QdrantCollectionError(
                f"Unexpected error checking collection '{name}': {e.__class__.__name__}({str(e)})"
            )
    return None


def qdrant_retrieve(
    query: str, collection_name: Optional[str] = None, limit: int = 5
) -> str:
    """
    Queries Qdrant for relevant context snippets based on a text query.

    Args:
        query (str): The search query.
        collection_name (Optional[str]): Name of the Qdrant collection to use.
        limit (int): Number of results to retrieve.

    Returns:
        str: Concatenated context string from retrieved payloads.
    """
    try:
        settings = get_settings()
        target = first_existing_collection(
            [c for c in [collection_name, settings.DEFAULT_COLLECTION] if c]
        )
        if not target:
            print("[qdrant_retrieve] No existing collection found.")
            return ""

        vec_size = get_vector_size(target)
        if not vec_size:
            print(f"[qdrant_retrieve] Cannot detect vector size for '{target}'.")
            return ""

        model = get_embedding_model()
        query_vector = ensure_vector_size(model.encode(query), vec_size)

        client = get_qdrant_client()
        try:
            results = client.query_points(
                collection_name=target,
                query=query_vector,
                limit=limit,
                with_vectors=False,
                with_payload=True,
            )
        except ConnectionError as e:
            raise QdrantConnectionError(f"Connection error during query operation: {e}")
        except Exception as e:
            raise QdrantQueryError(f"Error during query operation: {e}")

        snippets: List[str] = []
        for point in results.points:
            payload = point.payload or {}
            snippet = (
                payload.get("doc")
                or payload.get("notes")
                or payload.get("product_name")
                or ""
            )
            product_id = payload.get("product_id")
            if product_id:
                snippet = f"[{product_id}] {snippet}"
            if snippet:
                snippets.append(snippet)

        context = " \n".join(snippets)
        return context

    except QdrantConnectionError as e:
        print(f"[qdrant_retrieve] QdrantConnectionError: {e}")
        return ""
    except QdrantCollectionError as e:
        print(f"[qdrant_retrieve] QdrantCollectionError: {e}")
        return ""
    except QdrantQueryError as e:
        print(f"[qdrant_retrieve] QdrantQueryError: {e}")
        return ""
    except QdrantModuleError as e:
        print(f"[qdrant_retrieve] QdrantModuleError: {e}")
        return ""
