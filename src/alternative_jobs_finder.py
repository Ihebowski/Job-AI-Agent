"""
Alternative Jobs Finder - AI-Powered Career Path Expansion
Suggests related and transferable job roles based on skills and domain using TinyLlama.
"""

import json
import os
from typing import Dict, List, Optional
from datetime import datetime

import requests
from loguru import logger


class AlternativeJobsFinder:
    """
    Finds alternative job titles and roles that match the user's skills and domain.
    Uses AI to suggest related positions, transferable roles, and career opportunities.
    """
    
    def __init__(self, config: Dict, cv_profile: Dict):
        """
        Initialize the Alternative Jobs Finder.
        
        Args:
            config: Application configuration
            cv_profile: Parsed CV profile with skills and experience
        """
        self.config = config
        self.cv_profile = cv_profile
        self.ai_config = config.get('ai_integration', {})
        
        # Setup AI client (prioritize TinyLlama/Ollama)
        self.provider = self.ai_config.get('provider', 'ollama')
        if self.provider == 'ollama':
            self.base_url = self.ai_config['ollama']['base_url']
            self.model = self.ai_config['ollama'].get('model', 'tinyllama')
        elif self.provider == 'deepseek':
            self.api_key = os.getenv(self.ai_config['deepseek']['api_key_env'])
            self.base_url = self.ai_config['deepseek']['base_url']
            self.model = self.ai_config['deepseek']['model']
        
        self.cached_alternatives = None
    
    def find_alternative_jobs(self, domain: Optional[str] = None, force_regenerate: bool = False) -> Dict:
        """
        Find alternative job titles based on user's domain and skills.
        
        Args:
            domain: Specific domain to focus on (e.g., "IT", "Software Development")
                   If None, will infer from CV profile
            force_regenerate: Force regeneration even if cached
            
        Returns:
            Dictionary with alternative job categories and titles
        """
        if not force_regenerate and self.cached_alternatives:
            return self.cached_alternatives
        
        # Extract key information from CV
        primary_skills = self.cv_profile.get('primary_skills', [])
        secondary_skills = self.cv_profile.get('secondary_skills', [])
        primary_titles = self.cv_profile.get('primary_job_titles', [])
        experience_years = self.cv_profile.get('years_of_experience', 0)
        summary = self.cv_profile.get('summary', '')
        
        # Infer domain if not provided
        if domain is None:
            domain = self._infer_domain(primary_skills, primary_titles, summary)
        
        logger.info(f"Finding alternative jobs in domain: {domain}")
        
        # Generate alternatives using AI
        alternatives = self._generate_alternatives_with_ai(
            domain=domain,
            primary_skills=primary_skills,
            secondary_skills=secondary_skills,
            primary_titles=primary_titles,
            experience_years=experience_years,
            summary=summary
        )
        
        self.cached_alternatives = alternatives
        return alternatives
    
    def _infer_domain(self, skills: List[str], titles: List[str], summary: str) -> str:
        """
        Infer the professional domain from skills and titles.
        
        Args:
            skills: List of technical skills
            titles: List of job titles
            summary: Professional summary
            
        Returns:
            Inferred domain (e.g., "IT", "Software Development", "Data Science")
        """
        # Tech/IT indicators
        tech_keywords = [
            'developer', 'engineer', 'programmer', 'software', 'mobile', 'web',
            'frontend', 'backend', 'fullstack', 'devops', 'cloud', 'data',
            'flutter', 'react', 'python', 'java', 'javascript', 'programming'
        ]
        
        combined_text = ' '.join(skills + titles + [summary]).lower()
        
        if any(keyword in combined_text for keyword in tech_keywords):
            return "IT & Software Development"
        
        return "Professional Services"
    
    def _generate_alternatives_with_ai(
        self,
        domain: str,
        primary_skills: List[str],
        secondary_skills: List[str],
        primary_titles: List[str],
        experience_years: int,
        summary: str
    ) -> Dict:
        """
        Use AI to generate alternative job suggestions.
        
        Returns:
            Dictionary with categorized alternative jobs
        """
        prompt = f"""You are a career advisor specializing in {domain}. Based on the candidate's profile, suggest alternative job titles and roles they could pursue.

CANDIDATE PROFILE:
Domain: {domain}
Years of Experience: {experience_years}
Current Role(s): {', '.join(primary_titles[:3])}
Primary Skills: {', '.join(primary_skills[:10])}
Secondary Skills: {', '.join(secondary_skills[:8])}
Summary: {summary[:300]}

TASK:
Identify alternative job roles in {domain} that this candidate could apply for based on their transferable skills. Consider:
1. Closely Related Roles - Similar positions with different titles
2. Adjacent Roles - Positions requiring overlapping skills
3. Entry-Level Alternatives - If experienced, roles they could easily handle
4. Specialized Niches - Specific sub-domains within their expertise
5. Support/Operational Roles - Related technical support or operations positions

IMPORTANT:
- Focus on realistic, attainable positions
- Consider both technical and semi-technical roles
- Include roles that use their core skills in different contexts
- For IT domains, include support, QA, DevOps, product roles, etc.

OUTPUT FORMAT:
Return a JSON object with this structure:
{{
  "domain": "{domain}",
  "alternative_jobs": {{
    "closely_related": ["Job Title 1", "Job Title 2", ...],
    "adjacent_roles": ["Job Title 1", "Job Title 2", ...],
    "support_operations": ["Job Title 1", "Job Title 2", ...],
    "specialized_niches": ["Job Title 1", "Job Title 2", ...],
    "transitional_roles": ["Job Title 1", "Job Title 2", ...]
  }},
  "reasoning": {{
    "closely_related": "Brief explanation of why these roles fit",
    "adjacent_roles": "Brief explanation",
    "support_operations": "Brief explanation",
    "specialized_niches": "Brief explanation",
    "transitional_roles": "Brief explanation"
  }}
}}

Provide ONLY the JSON object, no additional text."""

        try:
            if self.provider == 'ollama':
                return self._call_ollama(prompt)
            elif self.provider == 'deepseek':
                return self._call_deepseek(prompt)
        except Exception as e:
            logger.error(f"Error generating alternatives with AI: {e}")
            return self._fallback_alternatives(domain, primary_skills, primary_titles)
    
    def _call_ollama(self, prompt: str) -> Dict:
        """Call Ollama API for alternative job suggestions."""
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 1000
                    }
                },
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            
            # Extract JSON from response
            response_text = result.get('response', '')
            alternatives = self._extract_json(response_text)
            
            if alternatives:
                logger.info(f"Generated alternative jobs using {self.model}")
                return alternatives
            else:
                logger.warning("Could not parse AI response, using fallback")
                return self._fallback_alternatives("IT", [], [])
                
        except Exception as e:
            logger.error(f"Ollama API error: {e}")
            return self._fallback_alternatives("IT", [], [])
    
    def _call_deepseek(self, prompt: str) -> Dict:
        """Call DeepSeek API for alternative job suggestions."""
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                    "max_tokens": 1000
                },
                timeout=30
            )
            response.raise_for_status()
            result = response.json()
            
            response_text = result['choices'][0]['message']['content']
            alternatives = self._extract_json(response_text)
            
            if alternatives:
                logger.info(f"Generated alternative jobs using {self.model}")
                return alternatives
            else:
                logger.warning("Could not parse AI response, using fallback")
                return self._fallback_alternatives("IT", [], [])
                
        except Exception as e:
            logger.error(f"DeepSeek API error: {e}")
            return self._fallback_alternatives("IT", [], [])
    
    def _extract_json(self, text: str) -> Optional[Dict]:
        """Extract JSON object from AI response text."""
        try:
            # Try direct parsing first
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to find JSON within text
            import re
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
        return None
    
    def _fallback_alternatives(self, domain: str, skills: List[str], titles: List[str]) -> Dict:
        """
        Provide fallback alternative jobs when AI is unavailable.
        
        Args:
            domain: Professional domain
            skills: List of skills
            titles: List of current job titles
            
        Returns:
            Dictionary with basic alternative job suggestions
        """
        # IT-specific fallback alternatives
        it_alternatives = {
            "domain": domain,
            "alternative_jobs": {
                "closely_related": [
                    "Software Developer",
                    "Application Developer",
                    "Frontend Developer",
                    "Backend Developer",
                    "Full Stack Developer"
                ],
                "adjacent_roles": [
                    "QA Engineer",
                    "Software Tester",
                    "DevOps Engineer",
                    "Build Engineer",
                    "Release Engineer"
                ],
                "support_operations": [
                    "Technical Support Engineer",
                    "IT Support Specialist",
                    "Application Support Engineer",
                    "Systems Administrator",
                    "Desktop Support Technician"
                ],
                "specialized_niches": [
                    "Mobile App Developer",
                    "Web Developer",
                    "UI/UX Developer",
                    "API Developer",
                    "Integration Specialist"
                ],
                "transitional_roles": [
                    "Junior Developer",
                    "Technical Consultant",
                    "Solutions Engineer",
                    "Product Support Engineer",
                    "Implementation Specialist"
                ]
            },
            "reasoning": {
                "closely_related": "Direct equivalents to current developer role",
                "adjacent_roles": "Technical roles requiring similar skills but different focus",
                "support_operations": "Operational and support positions using technical knowledge",
                "specialized_niches": "Domain-specific development positions",
                "transitional_roles": "Entry points or consulting positions leveraging technical skills"
            }
        }
        
        logger.info("Using fallback alternative jobs")
        return it_alternatives
    
    def get_all_alternative_titles(self) -> List[str]:
        """
        Get a flat list of all alternative job titles.
        
        Returns:
            List of all alternative job titles
        """
        if not self.cached_alternatives:
            self.find_alternative_jobs()
        
        all_titles = []
        alt_jobs = self.cached_alternatives.get('alternative_jobs', {})
        
        for category, titles in alt_jobs.items():
            if isinstance(titles, list):
                all_titles.extend(titles)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_titles = []
        for title in all_titles:
            if title.lower() not in seen:
                seen.add(title.lower())
                unique_titles.append(title)
        
        return unique_titles
    
    def get_categorized_alternatives(self) -> Dict[str, List[str]]:
        """
        Get alternative jobs organized by category.
        
        Returns:
            Dictionary with categories as keys and job titles as values
        """
        if not self.cached_alternatives:
            self.find_alternative_jobs()
        
        return self.cached_alternatives.get('alternative_jobs', {})
    
    def get_reasoning(self) -> Dict[str, str]:
        """
        Get explanations for why alternative jobs were suggested.
        
        Returns:
            Dictionary with categories and their reasoning
        """
        if not self.cached_alternatives:
            self.find_alternative_jobs()
        
        return self.cached_alternatives.get('reasoning', {})
    
    def print_alternatives_summary(self):
        """Print a formatted summary of alternative job suggestions."""
        if not self.cached_alternatives:
            self.find_alternative_jobs()
        
        domain = self.cached_alternatives.get('domain', 'Unknown')
        alternatives = self.cached_alternatives.get('alternative_jobs', {})
        reasoning = self.cached_alternatives.get('reasoning', {})
        
        print(f"\n{'='*80}")
        print(f"ALTERNATIVE JOB SUGGESTIONS FOR: {domain}")
        print(f"{'='*80}\n")
        
        category_labels = {
            'closely_related': '🎯 CLOSELY RELATED ROLES',
            'adjacent_roles': '🔄 ADJACENT ROLES',
            'support_operations': '🛠️  SUPPORT & OPERATIONS',
            'specialized_niches': '⭐ SPECIALIZED NICHES',
            'transitional_roles': '🚀 TRANSITIONAL ROLES'
        }
        
        for category, titles in alternatives.items():
            label = category_labels.get(category, category.replace('_', ' ').title())
            print(f"{label}")
            print(f"{'-'*80}")
            
            for title in titles:
                print(f"  • {title}")
            
            if category in reasoning:
                print(f"\n  💡 {reasoning[category]}")
            
            print()
        
        print(f"{'='*80}")
        print(f"Total Alternative Roles Found: {len(self.get_all_alternative_titles())}")
        print(f"{'='*80}\n")
    
    def get_prioritized_alternatives(self) -> Dict[str, List[str]]:
        """
        Get alternative jobs organized by priority levels for staged searching.
        
        Priority Order:
        1. High Priority: Closely related and specialized niches (best matches)
        2. Medium Priority: Adjacent roles (transferable skills)
        3. Low Priority: Support/operations and transitional (backup options)
        
        Returns:
            Dictionary with priority levels and corresponding job titles
        """
        if not self.cached_alternatives:
            self.find_alternative_jobs()
        
        categorized = self.cached_alternatives.get('alternative_jobs', {})
        
        prioritized = {
            'high_priority': [],
            'medium_priority': [],
            'low_priority': []
        }
        
        # High priority: Best skill matches
        prioritized['high_priority'].extend(categorized.get('closely_related', []))
        prioritized['high_priority'].extend(categorized.get('specialized_niches', []))
        
        # Medium priority: Transferable skills
        prioritized['medium_priority'].extend(categorized.get('adjacent_roles', []))
        
        # Low priority: Support and entry roles
        prioritized['low_priority'].extend(categorized.get('support_operations', []))
        prioritized['low_priority'].extend(categorized.get('transitional_roles', []))
        
        return prioritized
