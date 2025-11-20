"""
Job Matcher - AI-Powered Job Relevance Scoring
Matches job listings against CV profile using semantic similarity and AI analysis.
"""

import os
from typing import Dict, List, Optional, Tuple
from datetime import datetime

import requests
from loguru import logger

try:
    from sentence_transformers import SentenceTransformer
    import numpy as np
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    logger.warning("sentence-transformers not installed. Semantic matching will not work.")
    EMBEDDINGS_AVAILABLE = False


class JobMatcher:
    """Match jobs against CV profile using multiple strategies."""
    
    def __init__(self, config: Dict, cv_profile: Dict):
        self.config = config
        self.cv_profile = cv_profile
        self.ai_config = config.get('ai_integration', {})
        self.job_prefs = config.get('cv_profile', {}).get('job_preferences', {})
        
        # Initialize embedding model for semantic matching
        self.embedding_model = None
        if EMBEDDINGS_AVAILABLE and self.job_prefs.get('use_semantic_matching', True):
            try:
                model_name = config.get('classifier', {}).get('embedding_model', 
                                                              'paraphrase-multilingual-MiniLM-L12-v2')
                self.embedding_model = SentenceTransformer(model_name)
                logger.info(f"Loaded embedding model: {model_name}")
            except Exception as e:
                logger.warning(f"Could not load embedding model: {e}")
        
        # AI client for explain matches
        self.provider = self.ai_config.get('provider', 'deepseek')
        if self.provider == 'deepseek':
            self.api_key = os.getenv(self.ai_config['deepseek']['api_key_env'])
            self.base_url = self.ai_config['deepseek']['base_url']
            self.model = self.ai_config['deepseek']['model']
        elif self.provider == 'ollama':
            self.base_url = self.ai_config['ollama']['base_url']
            self.model = self.ai_config['ollama']['model']
        
        # Extract key info from CV profile
        self.user_skills = self._normalize_skills(
            cv_profile.get('primary_skills', []) + 
            cv_profile.get('secondary_skills', [])
        )
        self.primary_titles = [t.lower() for t in cv_profile.get('primary_job_titles', [])]
        self.acceptable_titles = [t.lower() for t in cv_profile.get('acceptable_job_titles', [])]
        self.experience_years = cv_profile.get('years_of_experience', 0)
        
    def _normalize_skills(self, skills: List[str]) -> List[str]:
        """Normalize skill names for matching."""
        return [skill.lower().strip() for skill in skills]
    
    def match_job(self, job: Dict) -> Tuple[float, str, Dict]:
        """
        Calculate match score for a job against CV profile.
        
        Args:
            job: Job dictionary with keys: title, company, location, description, etc.
            
        Returns:
            Tuple of (match_score, match_reason, details)
            - match_score: 0.0 to 1.0
            - match_reason: Brief explanation
            - details: Detailed breakdown
        """
        scores = {
            'title_match': 0.0,
            'skill_match': 0.0,
            'semantic_match': 0.0,
            'experience_match': 0.0,
            'location_match': 0.0
        }
        
        job_title = job.get('title', '').lower()
        job_description = job.get('description', '')
        
        # 1. Title matching (35% weight)
        title_score = self._match_title(job_title)
        scores['title_match'] = title_score
        
        # 2. Skill matching (35% weight)
        skill_score = self._match_skills(job_description)
        scores['skill_match'] = skill_score
        
        # 3. Semantic matching (20% weight)
        if self.embedding_model and job_description:
            semantic_score = self._semantic_match(job_description)
            scores['semantic_match'] = semantic_score
        
        # 4. Experience level matching (5% weight)
        exp_score = self._match_experience_level(job_title, job_description)
        scores['experience_match'] = exp_score
        
        # 5. Location matching (5% weight)
        location_score = self._match_location(job.get('location', ''))
        scores['location_match'] = location_score
        
        # Calculate weighted score
        weights = {
            'title_match': 0.35,
            'skill_match': 0.35,
            'semantic_match': 0.20,
            'experience_match': 0.05,
            'location_match': 0.05
        }
        
        final_score = sum(scores[k] * weights[k] for k in scores)
        
        # Generate reason
        reason = self._generate_match_reason(scores, job_title)
        
        # Detailed breakdown
        details = {
            'scores': scores,
            'weights': weights,
            'final_score': final_score,
            'matched_skills': self._extract_matched_skills(job_description),
            'match_category': self._categorize_match(final_score, title_score)
        }
        
        return final_score, reason, details
    
    def _match_title(self, job_title: str) -> float:
        """Match job title against user's primary and acceptable titles."""
        
        # Exact match with primary titles
        for title in self.primary_titles:
            if title in job_title or job_title in title:
                return 1.0
        
        # Partial match with primary titles
        for title in self.primary_titles:
            title_words = set(title.split())
            job_words = set(job_title.split())
            overlap = len(title_words & job_words)
            if overlap > 0:
                return 0.7 + (0.3 * overlap / max(len(title_words), len(job_words)))
        
        # Match with acceptable titles (related roles)
        for title in self.acceptable_titles:
            if title in job_title or job_title in title:
                return 0.6
        
        # Partial match with acceptable titles
        for title in self.acceptable_titles:
            title_words = set(title.split())
            job_words = set(job_title.split())
            overlap = len(title_words & job_words)
            if overlap > 0:
                return 0.4 + (0.2 * overlap / max(len(title_words), len(job_words)))
        
        # Check for related keywords
        related_keywords = ['developer', 'engineer', 'programmer', 'it', 'technical', 
                           'software', 'support', 'analyst', 'specialist']
        for keyword in related_keywords:
            if keyword in job_title:
                return 0.3
        
        return 0.0
    
    def _match_skills(self, job_description: str) -> float:
        """Match user skills against job description."""
        
        if not job_description or not self.user_skills:
            return 0.0
        
        job_desc_lower = job_description.lower()
        
        matched_skills = 0
        total_skills = len(self.user_skills)
        
        for skill in self.user_skills:
            # Check for exact match
            if skill in job_desc_lower:
                matched_skills += 1
            # Check for partial match (for compound skills)
            elif any(word in job_desc_lower for word in skill.split() if len(word) > 2):
                matched_skills += 0.5
        
        if total_skills == 0:
            return 0.0
        
        match_ratio = matched_skills / total_skills
        
        # Boost if many skills match
        if match_ratio > 0.5:
            return min(1.0, match_ratio * 1.2)
        
        return match_ratio
    
    def _semantic_match(self, job_description: str) -> float:
        """Use embeddings to calculate semantic similarity."""
        
        try:
            # Create user profile text
            user_profile = f"""
            Skills: {', '.join(self.cv_profile.get('primary_skills', []))}
            Experience: {self.cv_profile.get('summary', '')}
            Roles: {', '.join(self.cv_profile.get('primary_job_titles', []))}
            """
            
            # Get embeddings
            user_embedding = self.embedding_model.encode(user_profile, convert_to_tensor=False)
            job_embedding = self.embedding_model.encode(job_description[:1000], convert_to_tensor=False)
            
            # Calculate cosine similarity
            from numpy.linalg import norm
            similarity = np.dot(user_embedding, job_embedding) / (norm(user_embedding) * norm(job_embedding))
            
            # Normalize to 0-1 range
            normalized = (similarity + 1) / 2
            
            return float(normalized)
            
        except Exception as e:
            logger.warning(f"Error in semantic matching: {e}")
            return 0.0
    
    def _match_experience_level(self, job_title: str, job_description: str) -> float:
        """Match experience level requirements."""
        
        combined = (job_title + ' ' + job_description).lower()
        
        # Determine required level
        if any(word in combined for word in ['senior', 'lead', 'principal', 'staff']):
            required_years = 5
        elif any(word in combined for word in ['junior', 'entry-level', 'graduate']):
            required_years = 0
        elif any(word in combined for word in ['mid-level', 'intermediate']):
            required_years = 3
        else:
            required_years = 2  # Default
        
        # Compare with user's experience
        if self.experience_years >= required_years:
            return 1.0
        elif self.experience_years >= required_years * 0.7:
            return 0.7
        elif self.experience_years >= required_years * 0.5:
            return 0.4
        else:
            return 0.2  # Still possible, just lower match
    
    def _match_location(self, job_location: str) -> float:
        """Match job location preferences."""
        
        if not job_location:
            return 0.5  # Unknown location
        
        job_loc_lower = job_location.lower()
        work_prefs = self.cv_profile.get('work_preferences', {})
        user_location = self.cv_profile.get('personal', {}).get('location', '').lower()
        
        # Remote jobs
        if any(word in job_loc_lower for word in ['remote', 'anywhere', 'home']):
            if work_prefs.get('remote', True):
                return 1.0
            else:
                return 0.5
        
        # Location match
        if user_location and any(loc in job_loc_lower for loc in user_location.split(',')):
            return 1.0
        
        # Germany (default preference)
        if 'germany' in job_loc_lower or 'deutschland' in job_loc_lower:
            return 0.8
        
        # Relocation
        if work_prefs.get('relocation', False):
            return 0.6
        
        return 0.3
    
    def _extract_matched_skills(self, job_description: str) -> List[str]:
        """Extract which user skills are mentioned in job description."""
        
        if not job_description:
            return []
        
        job_desc_lower = job_description.lower()
        matched = []
        
        for skill in self.user_skills:
            if skill in job_desc_lower:
                matched.append(skill)
        
        return matched
    
    def _categorize_match(self, final_score: float, title_score: float) -> str:
        """Categorize the match quality."""
        
        if final_score >= 0.8:
            return "excellent_match"
        elif final_score >= 0.6:
            return "good_match"
        elif final_score >= 0.4:
            return "potential_match"
        elif title_score >= 0.6:  # Related role even if lower score
            return "related_role"
        else:
            return "weak_match"
    
    def _generate_match_reason(self, scores: Dict, job_title: str) -> str:
        """Generate human-readable match reason."""
        
        reasons = []
        
        if scores['title_match'] >= 0.7:
            reasons.append("strong title match")
        elif scores['title_match'] >= 0.4:
            reasons.append("related role")
        
        if scores['skill_match'] >= 0.5:
            reasons.append("many matching skills")
        elif scores['skill_match'] >= 0.3:
            reasons.append("some matching skills")
        
        if scores['semantic_match'] >= 0.6:
            reasons.append("good semantic fit")
        
        if not reasons:
            reasons.append("basic match")
        
        return ", ".join(reasons)
    
    def should_apply_to_job(self, job: Dict, min_score: Optional[float] = None) -> Tuple[bool, float, str]:
        """
        Determine if user should apply to this job.
        
        Args:
            job: Job dictionary
            min_score: Minimum score threshold (uses config default if not provided)
            
        Returns:
            Tuple of (should_apply, match_score, reason)
        """
        if min_score is None:
            min_score = self.job_prefs.get('min_match_score', 0.6)
        
        score, reason, details = self.match_job(job)
        
        should_apply = score >= min_score
        
        # Log decision
        if should_apply:
            logger.info(f"✓ Match found: {job.get('title')} at {job.get('company')} (score: {score:.2f})")
        else:
            logger.debug(f"✗ Skipped: {job.get('title')} at {job.get('company')} (score: {score:.2f})")
        
        return should_apply, score, reason
    
    def explain_match_with_ai(self, job: Dict, match_details: Dict) -> Optional[str]:
        """
        Use AI to generate detailed explanation of job match.
        
        Args:
            job: Job dictionary
            match_details: Match details from match_job()
            
        Returns:
            Detailed explanation string
        """
        if not self.ai_config.get('job_matching', {}).get('explain_matches', False):
            return None
        
        prompt = f"""Analyze this job match and provide a brief explanation (2-3 sentences) of why this job is a good or bad fit.

User Profile:
- Primary Skills: {', '.join(self.cv_profile.get('primary_skills', [])[:10])}
- Experience: {self.experience_years} years
- Primary Roles: {', '.join(self.cv_profile.get('primary_job_titles', []))}
- Acceptable Roles: {', '.join(self.cv_profile.get('acceptable_job_titles', []))}

Job:
- Title: {job.get('title')}
- Company: {job.get('company')}
- Location: {job.get('location')}
- Description: {job.get('description', '')[:500]}

Match Scores:
- Title Match: {match_details['scores']['title_match']:.2f}
- Skill Match: {match_details['scores']['skill_match']:.2f}
- Overall Score: {match_details['final_score']:.2f}
- Matched Skills: {', '.join(match_details['matched_skills'][:5])}

Explain briefly why this is or isn't a good fit, focusing on transferable skills if it's a related role."""

        try:
            if self.provider == 'deepseek':
                explanation = self._query_deepseek_text(prompt)
            elif self.provider == 'ollama':
                explanation = self._query_ollama_text(prompt)
            else:
                return None
            
            return explanation
            
        except Exception as e:
            logger.warning(f"Error generating AI explanation: {e}")
            return None
    
    def _query_deepseek_text(self, prompt: str) -> Optional[str]:
        """Query DeepSeek API for text response."""
        
        if not self.api_key:
            return None
        
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'model': self.model,
            'messages': [
                {'role': 'system', 'content': 'You are a career advisor analyzing job matches.'},
                {'role': 'user', 'content': prompt}
            ],
            'temperature': 0.4,
            'max_tokens': 200
        }
        
        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=headers,
            json=data,
            timeout=30
        )
        response.raise_for_status()
        
        result = response.json()
        return result['choices'][0]['message']['content'].strip()
    
    def _query_ollama_text(self, prompt: str) -> Optional[str]:
        """Query local Ollama for text response."""
        
        data = {
            'model': self.model,
            'prompt': prompt,
            'stream': False
        }
        
        response = requests.post(
            f"{self.base_url}/api/generate",
            json=data,
            timeout=60
        )
        response.raise_for_status()
        
        result = response.json()
        return result.get('response', '').strip()
