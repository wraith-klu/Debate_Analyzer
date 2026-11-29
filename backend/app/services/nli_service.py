"""
NLI Relation Linker Service for Debate Analyzer.
Computes support / attack relations between debater claims using a cross-encoder NLI model.
Zero training required. Compares current claim against active opposing claims.
"""
import logging
import time
from typing import List, Dict, Any, Optional

from backend.app.schemas.debate import NLILink

logger = logging.getLogger("debate-analyzer.nli-service")


class NLILinkerService:
    def __init__(self, model_name: str = "cross-encoder/nli-deberta-v3-small"):
        self.model_name = model_name
        self.model = None
        self._initialize()

    def _initialize(self):
        try:
            from sentence_transformers import CrossEncoder
            # Lazy load or initialize CrossEncoder
            self.model = CrossEncoder(self.model_name)
            logger.info(f"NLI CrossEncoder ({self.model_name}) loaded successfully.")
        except Exception as e:
            logger.warning(f"Failed to load CrossEncoder ({self.model_name}): {e}. Using heuristic fallback.")
            self.model = None

    def compare_claims(
        self,
        current_claim_id: str,
        current_claim_text: str,
        opponent_claims: List[Dict[str, str]]
    ) -> List[NLILink]:
        """
        Compares current claim against a list of opponent claims: [{'claim_id': ..., 'text': ...}].
        Returns links with ATTACK (contradiction) or SUPPORT (entailment).
        """
        links: List[NLILink] = []
        if not opponent_claims:
            return links

        pairs = [[opp["text"], current_claim_text] for opp in opponent_claims]
        
        if self.model:
            # Predict probabilities: [Contradiction, Entailment, Neutral]
            scores = self.model.predict(pairs, apply_softmax=True)
            for idx, opp in enumerate(opponent_claims):
                probs = scores[idx]
                contra_prob = float(probs[0])
                entail_prob = float(probs[1])
                
                if contra_prob >= 0.60:
                    links.append(NLILink(
                        source_claim_id=current_claim_id,
                        target_claim_id=opp["claim_id"],
                        relation="ATTACK",
                        confidence=contra_prob
                    ))
                elif entail_prob >= 0.65:
                    links.append(NLILink(
                        source_claim_id=current_claim_id,
                        target_claim_id=opp["claim_id"],
                        relation="SUPPORT",
                        confidence=entail_prob
                    ))
        else:
            # Heuristic keyword contradiction matcher
            curr_lower = current_claim_text.lower()
            negation_words = ["disagree", "incorrect", "false", "misleading", "flawed", "fails to", "untrue", "overlooks"]
            for opp in opponent_claims:
                opp_lower = opp["text"].lower()
                # Check for negation or shared topic with opposing stance
                if any(w in curr_lower for w in negation_words):
                    links.append(NLILink(
                        source_claim_id=current_claim_id,
                        target_claim_id=opp["claim_id"],
                        relation="ATTACK",
                        confidence=0.72
                    ))

        return links


nli_service = NLILinkerService()
