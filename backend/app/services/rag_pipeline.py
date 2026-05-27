"""
Retrieval-Augmented Generation pipeline.
Loads the financial knowledge base, creates embeddings with sentence-transformers,
indexes them in FAISS, and retrieves relevant context for any query.

Now returns structured rule matches with weights and scoring impact.
"""

import json
import os
import re
import numpy as np
from typing import List, Dict, Optional, Any
from app.utils.logger import get_logger

logger = get_logger("rag_pipeline")


class RAGPipeline:
    """
    Full RAG pipeline:
    1. Load knowledge base (JSON)
    2. Chunk documents into embeddable text
    3. Encode with sentence-transformers
    4. Index in FAISS for fast similarity search
    5. Retrieve top-k relevant chunks for any query
    6. Extract actionable rules with scoring weights
    """

    def __init__(self, knowledge_base_path: str, embedding_model: str = "all-MiniLM-L6-v2"):
        self.kb_path = knowledge_base_path
        self.embedding_model_name = embedding_model
        self.model = None
        self.index = None
        self.chunks: List[Dict] = []
        self.knowledge_base: List[Dict] = []
        self._ready = False

    @property
    def is_ready(self) -> bool:
        return self._ready

    @property
    def entry_count(self) -> int:
        return len(self.knowledge_base)

    def initialize(self):
        """Run the full pipeline setup. Call once at startup."""
        try:
            logger.info("Starting RAG pipeline initialization...")
            self._load_knowledge_base()
            self._create_chunks()
            self._load_embedding_model()
            self._build_index()
            self._ready = True
            logger.info(f"RAG pipeline ready: {len(self.chunks)} chunks indexed")
        except Exception as e:
            logger.error(f"Failed to initialize RAG pipeline: {e}")
            raise

    def _load_knowledge_base(self):
        """Load the JSON knowledge base from disk."""
        if not os.path.exists(self.kb_path):
            raise FileNotFoundError(f"Knowledge base not found at {self.kb_path}")

        with open(self.kb_path, "r", encoding="utf-8") as f:
            self.knowledge_base = json.load(f)

        logger.info(f"Loaded {len(self.knowledge_base)} knowledge base entries")

    def _create_chunks(self):
        """
        Convert each knowledge base entry into a text chunk for embedding.
        We combine multiple fields into a single searchable string.
        """
        self.chunks = []

        for entry in self.knowledge_base:
            # Build a rich text representation combining all fields
            parts = []

            if entry.get("title"):
                parts.append(f"Topic: {entry['title']}")
            if entry.get("category"):
                parts.append(f"Category: {entry['category']}")
            if entry.get("scenario"):
                parts.append(f"Scenario: {entry['scenario']}")
            if entry.get("context"):
                parts.append(f"Context: {entry['context']}")
            if entry.get("rules"):
                rules_text = " | ".join(entry["rules"])
                parts.append(f"Rules: {rules_text}")
            if entry.get("outcome"):
                parts.append(f"Outcome: {entry['outcome']}")
            if entry.get("advice"):
                parts.append(f"Advice: {entry['advice']}")

            chunk_text = "\n".join(parts)

            self.chunks.append({
                "text": chunk_text,
                "metadata": entry,
            })

        logger.info(f"Created {len(self.chunks)} text chunks")

    def _load_embedding_model(self):
        """Load the sentence-transformer model for encoding text."""
        from sentence_transformers import SentenceTransformer

        logger.info(f"Loading embedding model: {self.embedding_model_name}")
        self.model = SentenceTransformer(self.embedding_model_name)
        logger.info("Embedding model loaded")

    def _build_index(self):
        """Encode all chunks and build the FAISS index."""
        import faiss

        texts = [chunk["text"] for chunk in self.chunks]
        logger.info(f"Encoding {len(texts)} chunks...")

        embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        embeddings = embeddings.astype("float32")

        # Normalize for cosine similarity
        faiss.normalize_L2(embeddings)

        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)  # Inner product after L2 norm = cosine similarity
        self.index.add(embeddings)

        logger.info(f"FAISS index built: {self.index.ntotal} vectors, dimension={dimension}")

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Find the most relevant knowledge base entries for a given query.
        Returns chunks ranked by similarity score.
        """
        if not self._ready:
            logger.warning("RAG pipeline not initialized, returning empty results")
            return []

        import faiss

        # Encode the query
        query_embedding = self.model.encode([query], convert_to_numpy=True).astype("float32")
        faiss.normalize_L2(query_embedding)

        # Search
        scores, indices = self.index.search(query_embedding, min(top_k, len(self.chunks)))

        results = []
        for i, idx in enumerate(indices[0]):
            if idx < 0 or idx >= len(self.chunks):
                continue

            results.append({
                "chunk": self.chunks[idx],
                "score": float(scores[0][i]),
                "rank": i + 1,
            })

        logger.info(f"Retrieved {len(results)} chunks for query (top score: "
                     f"{results[0]['score']:.3f})" if results else "No results found")

        return results

    def get_relevant_rules(self, query: str, top_k: int = 5) -> List[str]:
        """Convenience method: return just the rule text from retrieved chunks."""
        results = self.retrieve(query, top_k)
        rules = []

        for r in results:
            metadata = r["chunk"]["metadata"]
            if metadata.get("rules"):
                rules.extend(metadata["rules"])
            if metadata.get("advice"):
                rules.append(metadata["advice"])

        # Deduplicate while preserving order
        seen = set()
        unique_rules = []
        for rule in rules:
            if rule not in seen:
                seen.add(rule)
                unique_rules.append(rule)

        return unique_rules[:10]  # Cap at 10 rules

    def get_relevant_context(self, query: str, top_k: int = 5) -> str:
        """
        Build a context string from retrieved chunks, suitable for
        augmenting an LLM prompt.
        """
        results = self.retrieve(query, top_k)
        if not results:
            return "No relevant financial knowledge found for this query."

        context_parts = []
        for i, r in enumerate(results, 1):
            context_parts.append(f"--- Reference {i} (relevance: {r['score']:.2f}) ---")
            context_parts.append(r["chunk"]["text"])
            context_parts.append("")

        return "\n".join(context_parts)

    def get_structured_rules(
        self,
        query: str,
        loan_params: Dict[str, Any],
        top_k: int = 6,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve chunks and extract structured, actionable rules
        with weights, explanations, and scoring impact.

        Each returned rule dict contains:
          - matched_rule: str
          - rule_weight: float (0-1, how relevant)
          - explanation: str
          - impact: 'positive' | 'negative' | 'neutral'
          - score_effect: float (points to add/subtract from score)
          - category: str
        """
        results = self.retrieve(query, top_k)
        if not results:
            return []

        structured = []
        loan_amount = loan_params.get("loan_amount", 0)
        rate = loan_params.get("interest_rate", 0)
        tenure = loan_params.get("tenure_years", 0)
        income = loan_params.get("monthly_income", 0)
        loan_type = loan_params.get("loan_type", "other")
        emi = loan_params.get("emi", 0)

        for r in results:
            meta = r["chunk"]["metadata"]
            sim_score = r["score"]  # 0 to 1 cosine similarity

            # Only use chunks with reasonable similarity
            if sim_score < 0.25:
                continue

            rules_list = meta.get("rules", [])
            advice = meta.get("advice", "")
            outcome = meta.get("outcome", "")
            category = meta.get("category", "general")
            title = meta.get("title", "")

            # Analyze each rule from this chunk against actual loan params
            for rule_text in rules_list:
                rule_analysis = self._analyze_rule(
                    rule_text, loan_amount, rate, tenure, income, emi, loan_type, sim_score
                )
                if rule_analysis:
                    rule_analysis["category"] = category
                    structured.append(rule_analysis)

            # Also analyze the advice as a rule
            if advice:
                advice_analysis = self._analyze_rule(
                    advice, loan_amount, rate, tenure, income, emi, loan_type, sim_score * 0.8
                )
                if advice_analysis:
                    advice_analysis["category"] = category
                    structured.append(advice_analysis)

        # Sort by absolute score_effect (most impactful first)
        structured.sort(key=lambda x: abs(x.get("score_effect", 0)), reverse=True)

        # Deduplicate by matched_rule
        seen = set()
        unique = []
        for s in structured:
            key = s["matched_rule"][:60]
            if key not in seen:
                seen.add(key)
                unique.append(s)

        return unique[:8]

    def _analyze_rule(
        self,
        rule_text: str,
        loan_amount: float,
        rate: float,
        tenure: int,
        income: float,
        emi: float,
        loan_type: str,
        relevance: float,
    ) -> Optional[Dict[str, Any]]:
        """
        Analyze a single rule text against the actual loan parameters.
        Returns a structured dict with impact assessment.
        """
        rule_lower = rule_text.lower()
        weight = min(1.0, relevance)

        # --- EMI/Income ratio rules ---
        if any(kw in rule_lower for kw in ["emi", "income", "affordab", "ratio", "salary"]):
            if income > 0 and emi > 0:
                ratio_pct = (emi / income) * 100

                # Extract threshold from rule if present (e.g., "30%", "40%", "50%")
                threshold_match = re.search(r'(\d+)\s*%', rule_text)
                threshold = float(threshold_match.group(1)) if threshold_match else 40

                if "exceed" in rule_lower or "above" in rule_lower or "more than" in rule_lower or ">" in rule_lower:
                    # Rule warns about exceeding threshold
                    if ratio_pct > threshold:
                        return {
                            "matched_rule": rule_text,
                            "rule_weight": weight,
                            "explanation": f"Your EMI is {ratio_pct:.0f}% of income, exceeding the {threshold:.0f}% threshold mentioned in this rule.",
                            "impact": "negative",
                            "score_effect": -weight * min(4.0, (ratio_pct - threshold) * 0.15),
                        }
                    else:
                        return {
                            "matched_rule": rule_text,
                            "rule_weight": weight,
                            "explanation": f"Your EMI is {ratio_pct:.0f}% of income, safely below the {threshold:.0f}% threshold.",
                            "impact": "positive",
                            "score_effect": weight * 2.0,
                        }

                elif "below" in rule_lower or "under" in rule_lower or "within" in rule_lower or "<" in rule_lower:
                    if ratio_pct < threshold:
                        return {
                            "matched_rule": rule_text,
                            "rule_weight": weight,
                            "explanation": f"Your EMI ratio of {ratio_pct:.0f}% meets the recommended threshold of under {threshold:.0f}%.",
                            "impact": "positive",
                            "score_effect": weight * 2.5,
                        }
                    else:
                        return {
                            "matched_rule": rule_text,
                            "rule_weight": weight,
                            "explanation": f"Your EMI ratio of {ratio_pct:.0f}% exceeds the recommended {threshold:.0f}% limit.",
                            "impact": "negative",
                            "score_effect": -weight * 3.0,
                        }

                # Generic EMI rule
                if ratio_pct > 45:
                    return {
                        "matched_rule": rule_text,
                        "rule_weight": weight,
                        "explanation": f"EMI consumes {ratio_pct:.0f}% of monthly income, which is beyond safe limits.",
                        "impact": "negative",
                        "score_effect": -weight * 3.5,
                    }
                elif ratio_pct > 35:
                    return {
                        "matched_rule": rule_text,
                        "rule_weight": weight,
                        "explanation": f"EMI is {ratio_pct:.0f}% of income, approaching the upper comfort zone.",
                        "impact": "negative",
                        "score_effect": -weight * 1.5,
                    }
                else:
                    return {
                        "matched_rule": rule_text,
                        "rule_weight": weight,
                        "explanation": f"EMI is {ratio_pct:.0f}% of income, within comfortable range.",
                        "impact": "positive",
                        "score_effect": weight * 2.0,
                    }

        # --- Interest rate rules ---
        if any(kw in rule_lower for kw in ["interest rate", "rate", "percent", "%"]):
            threshold_match = re.search(r'(\d+\.?\d*)\s*%', rule_text)
            if threshold_match:
                rule_rate = float(threshold_match.group(1))
                if "high" in rule_lower or "above" in rule_lower or "exceed" in rule_lower or "warning" in rule_lower:
                    if rate > rule_rate:
                        return {
                            "matched_rule": rule_text,
                            "rule_weight": weight,
                            "explanation": f"Your rate of {rate}% exceeds the {rule_rate}% warning threshold in this rule.",
                            "impact": "negative",
                            "score_effect": -weight * 2.5,
                        }
                    else:
                        return {
                            "matched_rule": rule_text,
                            "rule_weight": weight,
                            "explanation": f"Your rate of {rate}% is below the {rule_rate}% warning level.",
                            "impact": "positive",
                            "score_effect": weight * 1.5,
                        }

        # --- Tenure rules ---
        if any(kw in rule_lower for kw in ["tenure", "year", "duration", "term", "long"]):
            threshold_match = re.search(r'(\d+)\s*(?:year|yr)', rule_lower)
            if threshold_match:
                rule_tenure = int(threshold_match.group(1))
                if "long" in rule_lower or "exceed" in rule_lower or "penalty" in rule_lower or "above" in rule_lower or "more" in rule_lower:
                    if tenure > rule_tenure:
                        return {
                            "matched_rule": rule_text,
                            "rule_weight": weight,
                            "explanation": f"Your tenure of {tenure} years exceeds the {rule_tenure}-year threshold flagged in this rule.",
                            "impact": "negative",
                            "score_effect": -weight * 2.0,
                        }
                    else:
                        return {
                            "matched_rule": rule_text,
                            "rule_weight": weight,
                            "explanation": f"Your tenure of {tenure} years is within the recommended range.",
                            "impact": "positive",
                            "score_effect": weight * 1.0,
                        }

        # --- Loan type specific rules ---
        if loan_type in rule_lower:
            # General relevance bonus if it matches the loan type
            impact = "neutral"
            effect = 0.0
            explanation = f"This rule specifically applies to {loan_type} loans."

            if any(neg in rule_lower for neg in ["avoid", "risky", "danger", "warning", "careful", "bad"]):
                impact = "negative"
                effect = -weight * 1.5
                explanation = f"This {loan_type} loan guideline flags potential concerns."
            elif any(pos in rule_lower for pos in ["safe", "good", "recommend", "benefit", "advantage"]):
                impact = "positive"
                effect = weight * 1.5
                explanation = f"This {loan_type} loan guideline is favorable for your scenario."

            return {
                "matched_rule": rule_text,
                "rule_weight": weight,
                "explanation": explanation,
                "impact": impact,
                "score_effect": effect,
            }

        # --- Down payment / prepayment rules ---
        if any(kw in rule_lower for kw in ["down payment", "prepay", "prepayment", "part payment"]):
            return {
                "matched_rule": rule_text,
                "rule_weight": weight * 0.7,
                "explanation": "This rule about down payments and prepayments is relevant to reducing your overall cost.",
                "impact": "neutral",
                "score_effect": 0.0,
            }

        # --- Emergency fund rules ---
        if any(kw in rule_lower for kw in ["emergency", "buffer", "reserve", "savings"]):
            return {
                "matched_rule": rule_text,
                "rule_weight": weight * 0.6,
                "explanation": "Maintaining emergency savings is important when taking on a loan commitment.",
                "impact": "neutral",
                "score_effect": 0.0,
            }

        # Catch-all for remaining matched rules
        if relevance > 0.4:
            return {
                "matched_rule": rule_text,
                "rule_weight": weight * 0.5,
                "explanation": "This financial guideline is relevant to your loan scenario.",
                "impact": "neutral",
                "score_effect": 0.0,
            }

        return None
