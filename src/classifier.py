"""
Language Classifier - Hybrid AI System
Uses regex + sentence embeddings + LLM fallback to classify job language requirements.
"""

import re
import json
from typing import Dict, List, Optional, Tuple
from pathlib import Path

import numpy as np
from loguru import logger

try:
    from sentence_transformers import SentenceTransformer, util
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    logger.warning("sentence-transformers not installed. Only regex classifier will work.")
    EMBEDDINGS_AVAILABLE = False


class LanguageClassifier:
    """
    Classifies job postings by language requirement:
    - EnglishOnly
    - GermanRequired
    - Both
    - Unknown
    """
    
    def __init__(self, config: Dict):
        self.config = config
        self.embedding_model = None
        self.template_embeddings = {}
        
        # Regex patterns for fast path
        self.patterns = {
            'english_only': [
                r'\bfluent\s+(?:in\s+)?english\b',
                r'\benglish\s+(?:language\s+)?(?:proficiency|fluency)\b',
                r'\bexcellent\s+english\s+(?:communication\s+)?skills\b',
                r'\bnative\s+english\s+speaker\b',
                r'\benglish\s+is\s+(?:our\s+)?(?:company\s+)?language\b',
                r'\benglish\s+(?:working\s+)?environment\b',
                r'\bno\s+german\s+required\b',
                r'\benglis as\s+(?:business|working)\s+language\b',
            ],
            'german_required': [
                r'\bgerman\s+(?:language\s+)?(?:skills|proficiency|fluency)\s+required\b',
                r'\bdeutschkenntnisse\s+erforderlich\b',
                r'\bfließendes?\s+deutsch\b',
                r'\bdeutsch\s+(?:in\s+wort\s+und\s+schrift|zwingend|voraussetzung)\b',
                r'\bgerman\s+native\s+speaker\b',
                r'\bmuss\s+deutsch\s+sprechen\b',
                r'\bverhandlungssicheres?\s+deutsch\b',
            ],
            'both': [
                r'\b(?:english|englisch)\s+(?:and|und)\s+(?:german|deutsch)\b',
                r'\bbilingual\s+(?:in\s+)?(?:english|englisch)[/\s]+(?:german|deutsch)\b',
                r'\bboth\s+english\s+and\s+german\b',
                r'\benglisch\s+und\s+deutsch\s+erforderlich\b',
            ]
        }
        
        # Compile regex patterns
        self.compiled_patterns = {
            label: [re.compile(p, re.IGNORECASE) for p in patterns]
            for label, patterns in self.patterns.items()
        }
        
        # Initialize embedding model if available
        if EMBEDDINGS_AVAILABLE:
            self._init_embedding_model()
    
    def _init_embedding_model(self):
        """Initialize sentence transformer model."""
        try:
            model_name = self.config.get('embedding_model', 'paraphrase-multilingual-MiniLM-L12-v2')
            logger.info(f"Loading embedding model: {model_name}")
            self.embedding_model = SentenceTransformer(model_name)
            
            # Precompute template embeddings
            templates = self.config.get('templates', {})
            for label, phrases in templates.items():
                if phrases:
                    embeddings = self.embedding_model.encode(phrases, convert_to_tensor=True)
                    self.template_embeddings[label] = embeddings
                    logger.info(f"Precomputed {len(phrases)} embeddings for {label}")
            
        except Exception as e:
            logger.error(f"Failed to initialize embedding model: {e}")
            self.embedding_model = None
    
    def _regex_classify(self, text: str) -> Tuple[Optional[str], Optional[str]]:
        """Fast regex-based classification. Returns (label, evidence)."""
        text_lower = text.lower()
        
        # Check for strong signals
        for label, patterns in self.compiled_patterns.items():
            for pattern in patterns:
                match = pattern.search(text_lower)
                if match:
                    evidence = match.group(0)
                    return label, f"regex: {evidence}"
        
        return None, None
    
    def _embedding_classify(self, text: str, threshold: float = 0.35) -> Tuple[Optional[str], float, str]:
        """Embedding-based classification. Returns (label, confidence, evidence)."""
        if not self.embedding_model or not self.template_embeddings:
            return None, 0.0, ""
        
        try:
            # Extract relevant sentences (filter for language-related content)
            sentences = self._extract_language_sentences(text)
            if not sentences:
                return None, 0.0, "no language-related content"
            
            # Encode query text
            query_embedding = self.embedding_model.encode(sentences, convert_to_tensor=True)
            
            # Compare with templates
            best_label = None
            best_score = 0.0
            best_evidence = ""
            
            for label, template_embeddings in self.template_embeddings.items():
                # Compute cosine similarities
                similarities = util.pytorch_cos_sim(query_embedding, template_embeddings)
                max_sim = float(similarities.max())
                
                if max_sim > best_score:
                    best_score = max_sim
                    best_label = label
                    # Find which sentence matched best
                    sentence_idx = similarities.argmax() % len(sentences)
                    best_evidence = sentences[sentence_idx][:100]
            
            if best_score >= threshold:
                return best_label, best_score, f"embedding ({best_score:.2f}): {best_evidence}"
            
            return None, best_score, f"below threshold ({best_score:.2f})"
            
        except Exception as e:
            logger.error(f"Embedding classification error: {e}")
            return None, 0.0, str(e)
    
    def _extract_language_sentences(self, text: str, max_sentences: int = 5) -> List[str]:
        """Extract sentences that mention language requirements."""
        language_keywords = [
            'english', 'german', 'deutsch', 'language', 'sprache',
            'fluent', 'proficiency', 'native', 'speaker', 'communication'
        ]
        
        # Simple sentence splitting
        sentences = re.split(r'[.!?\n]+', text)
        
        # Filter sentences containing language keywords
        relevant = []
        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 10:
                continue
            if any(kw in sent.lower() for kw in language_keywords):
                relevant.append(sent)
                if len(relevant) >= max_sentences:
                    break
        
        return relevant
    
    def _llm_fallback_classify(self, text: str) -> Tuple[Optional[str], str]:
        """
        LLM-based fallback classification for ambiguous cases.
        This is a placeholder - implement with your chosen LLM.
        """
        # TODO: Implement with local llama.cpp or OpenAI API
        logger.debug("LLM fallback not yet implemented")
        return None, "llm not available"
    
    def classify(self, text: str, use_llm_fallback: bool = True) -> Dict:
        """
        Classify text using hybrid approach.
        Returns dict with label, confidence, evidence, and method.
        """
        if not text or len(text.strip()) < 20:
            return {
                'label': 'Unknown',
                'confidence': 0.0,
                'evidence': 'insufficient text',
                'method': 'none'
            }
        
        # Step 1: Try regex fast path
        if self.config.get('use_regex_fast_path', True):
            label, evidence = self._regex_classify(text)
            if label:
                # Map internal labels to output format
                label_map = {
                    'english_only': 'EnglishOnly',
                    'german_required': 'GermanRequired',
                    'both': 'Both'
                }
                return {
                    'label': label_map.get(label, 'Unknown'),
                    'confidence': 1.0,
                    'evidence': evidence,
                    'method': 'regex'
                }
        
        # Step 2: Try embedding classifier
        threshold = self.config.get('similarity_threshold', 0.35)
        label, confidence, evidence = self._embedding_classify(text, threshold)
        
        if label:
            label_map = {
                'english_only': 'EnglishOnly',
                'german_required': 'GermanRequired',
                'both': 'Both'
            }
            return {
                'label': label_map.get(label, 'Unknown'),
                'confidence': confidence,
                'evidence': evidence,
                'method': 'embedding'
            }
        
        # Step 3: Try LLM fallback for very low confidence cases
        llm_threshold = self.config.get('llm_fallback_threshold', 0.25)
        if use_llm_fallback and self.config.get('use_llm_fallback', True) and confidence < llm_threshold:
            label, evidence = self._llm_fallback_classify(text)
            if label:
                return {
                    'label': label,
                    'confidence': 0.8,  # LLM confidence
                    'evidence': evidence,
                    'method': 'llm'
                }
        
        # No classification possible
        return {
            'label': 'Unknown',
            'confidence': confidence,
            'evidence': evidence if evidence else 'no clear language requirement found',
            'method': 'none'
        }
    
    def classify_batch(self, texts: List[str]) -> List[Dict]:
        """Classify multiple texts efficiently."""
        return [self.classify(text) for text in texts]


def load_config(config_path: str = "config/config.json") -> Dict:
    """Load classifier configuration."""
    config_file = Path(config_path)
    if config_file.exists():
        with open(config_file, 'r') as f:
            data = json.load(f)
            return data.get('classifier', {})
    return {}


if __name__ == "__main__":
    # Test the classifier
    logger.add("logs/classifier.log", rotation="1 day")
    
    config = load_config()
    classifier = LanguageClassifier(config)
    
    # Test cases
    test_cases = [
        "We are looking for a Python developer. Fluent English required.",
        "Wir suchen einen Entwickler. Deutschkenntnisse erforderlich.",
        "This role requires both English and German language skills.",
        "Looking for a senior engineer to join our team.",
    ]
    
    print("\n=== Language Classification Tests ===\n")
    for text in test_cases:
        result = classifier.classify(text)
        print(f"Text: {text[:60]}...")
        print(f"Label: {result['label']}")
        print(f"Confidence: {result['confidence']:.2f}")
        print(f"Evidence: {result['evidence']}")
        print(f"Method: {result['method']}")
        print()
