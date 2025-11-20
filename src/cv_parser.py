"""
CV Parser - AI-Powered Resume Analysis
Extracts skills, experience, and job preferences from CV/resume using AI.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

import requests
from loguru import logger

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    logger.warning("PyPDF2 not installed. PDF parsing will not work.")
    PDF_AVAILABLE = False

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    logger.warning("python-docx not installed. DOCX parsing will not work.")
    DOCX_AVAILABLE = False


class CVParser:
    """Parse and analyze CV/resume using AI to extract relevant information."""
    
    def __init__(self, config: Dict):
        self.config = config
        self.cv_config = config.get('cv_profile', {})
        self.ai_config = config.get('ai_integration', {})
        
        self.cv_path = Path(self.cv_config.get('cv_path', 'data/cv.pdf'))
        self.profile_cache_path = Path(self.cv_config.get('profile_cache', 'data/cv_profile.json'))
        
        # Setup AI client
        self.provider = self.ai_config.get('provider', 'deepseek')
        if self.provider == 'deepseek':
            self.api_key = os.getenv(self.ai_config['deepseek']['api_key_env'])
            self.base_url = self.ai_config['deepseek']['base_url']
            self.model = self.ai_config['deepseek']['model']
        elif self.provider == 'ollama':
            self.base_url = self.ai_config['ollama']['base_url']
            self.model = self.ai_config['ollama']['model']
        
        self.cached_profile = None
    
    def get_or_parse_cv(self, force_reparse: bool = False) -> Optional[Dict]:
        """
        Get cached CV profile or parse CV if cache doesn't exist.
        
        Args:
            force_reparse: Force re-parsing even if cache exists
            
        Returns:
            Dictionary containing parsed CV information
        """
        # Check cache first
        if not force_reparse and self.profile_cache_path.exists():
            try:
                with open(self.profile_cache_path, 'r', encoding='utf-8') as f:
                    self.cached_profile = json.load(f)
                    logger.info(f"Loaded cached CV profile from {self.profile_cache_path}")
                    return self.cached_profile
            except Exception as e:
                logger.warning(f"Error loading cached profile: {e}")
        
        # Parse CV
        if not self.cv_path.exists():
            logger.error(f"CV file not found: {self.cv_path}")
            return None
        
        logger.info(f"Parsing CV from {self.cv_path}")
        cv_text = self._extract_text_from_cv()
        
        if not cv_text:
            logger.error("Could not extract text from CV")
            return None
        
        # Analyze with AI
        profile = self._analyze_cv_with_ai(cv_text)
        
        if profile:
            # Cache the result
            self._cache_profile(profile)
            self.cached_profile = profile
            return profile
        
        return None
    
    def _extract_text_from_cv(self) -> Optional[str]:
        """Extract text content from CV file (PDF, DOCX, or TXT)."""
        
        file_ext = self.cv_path.suffix.lower()
        
        try:
            if file_ext == '.pdf':
                return self._extract_from_pdf()
            elif file_ext in ['.docx', '.doc']:
                return self._extract_from_docx()
            elif file_ext == '.txt':
                with open(self.cv_path, 'r', encoding='utf-8') as f:
                    return f.read()
            else:
                logger.error(f"Unsupported CV file format: {file_ext}")
                return None
                
        except Exception as e:
            logger.error(f"Error extracting text from CV: {e}")
            return None
    
    def _extract_from_pdf(self) -> Optional[str]:
        """Extract text from PDF file."""
        if not PDF_AVAILABLE:
            logger.error("PyPDF2 not installed. Install with: pip install PyPDF2")
            return None
        
        try:
            text = []
            with open(self.cv_path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                for page in pdf_reader.pages:
                    text.append(page.extract_text())
            
            return '\n'.join(text)
        except Exception as e:
            logger.error(f"Error reading PDF: {e}")
            return None
    
    def _extract_from_docx(self) -> Optional[str]:
        """Extract text from DOCX file."""
        if not DOCX_AVAILABLE:
            logger.error("python-docx not installed. Install with: pip install python-docx")
            return None
        
        try:
            doc = Document(self.cv_path)
            text = []
            for paragraph in doc.paragraphs:
                text.append(paragraph.text)
            
            return '\n'.join(text)
        except Exception as e:
            logger.error(f"Error reading DOCX: {e}")
            return None
    
    def _analyze_cv_with_ai(self, cv_text: str) -> Optional[Dict]:
        """Use AI to analyze CV and extract structured information."""
        
        # Truncate CV to first 3000 characters for faster processing
        cv_text_short = cv_text[:3000] if len(cv_text) > 3000 else cv_text
        
        prompt = f"""You are a CV parser. Read the CV below and extract ACTUAL information from it into JSON format.

IMPORTANT: 
- Extract REAL data from the CV, not placeholder text
- If information is not in the CV, use null or empty array
- For years_of_experience, calculate from work history dates
- For primary_job_titles, list actual job titles from experience section
- For acceptable_job_titles, infer related roles based on skills

===== CV TEXT START =====
{cv_text_short}
===== CV TEXT END =====

Extract the information and return ONLY valid JSON in this exact structure:

{{
  "personal": {{
    "name": "ACTUAL person's name from CV",
    "email": "ACTUAL email from CV or null",
    "phone": "ACTUAL phone from CV or null",
    "location": "ACTUAL location/city from CV or null",
    "linkedin": "ACTUAL LinkedIn URL from CV or null"
  }},
  "summary": "Write a 2-3 sentence professional summary based on the CV content",
  "primary_skills": ["Extract ACTUAL main technical skills mentioned", "List 5-15 key skills"],
  "secondary_skills": ["Extract ACTUAL additional skills", "List 5-10 supporting skills"],
  "soft_skills": ["Extract ACTUAL soft skills mentioned", "Max 5-8 items"],
  "experience": [
    {{
      "title": "ACTUAL job title from CV",
      "company": "ACTUAL company name from CV",
      "duration": "ACTUAL duration (e.g., '2020-2023' or '3 years')",
      "responsibilities": ["ACTUAL key responsibilities listed in CV"]
    }}
  ],
  "education": [
    {{
      "degree": "ACTUAL degree name from CV",
      "institution": "ACTUAL university/school name",
      "year": "ACTUAL graduation year",
      "field": "ACTUAL field of study"
    }}
  ],
  "certifications": ["List ACTUAL certifications from CV, empty array if none"],
  "languages": [
    {{"language": "ACTUAL language from CV", "level": "ACTUAL proficiency level"}}
  ],
  "years_of_experience": "Calculate from work history, number only",
  "primary_job_titles": ["List ACTUAL job titles held", "Based on experience section"],
  "acceptable_job_titles": ["Infer 3-5 related job titles", "Based on skills and experience"],
  "work_preferences": {{
    "remote": "true if CV mentions remote work preference, false otherwise",
    "relocation": "true if CV mentions willing to relocate, false otherwise",
    "contract_type": ["full-time", "contract", "freelance - based on CV or defaults"],
    "preferred_industries": ["List industries mentioned in CV or infer from experience"]
  }}
}}

Rules:
1. Extract ONLY real information from the CV text above
2. Do NOT use placeholder text like "Full name" or "email@example.com"
3. If a field has no information in the CV, use null, empty string, or empty array
4. Calculate years_of_experience from the actual work history dates
5. Return ONLY the JSON object, no additional text or explanation"""

        try:
            if self.provider == 'deepseek':
                response = self._query_deepseek(prompt)
            elif self.provider == 'ollama':
                response = self._query_ollama(prompt)
            else:
                logger.error(f"Unknown AI provider: {self.provider}")
                return None
            
            return response
            
        except Exception as e:
            logger.error(f"Error analyzing CV with AI: {e}")
            return None
    
    def _query_deepseek(self, prompt: str) -> Optional[Dict]:
        """Query DeepSeek API."""
        
        if not self.api_key:
            logger.error("DeepSeek API key not found in environment")
            return None
        
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'model': self.model,
            'messages': [
                {
                    'role': 'system',
                    'content': 'You are an expert HR analyst and CV parser. Extract structured information accurately from resumes.'
                },
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'temperature': 0.2,
            'max_tokens': 3000
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=data,
                timeout=60
            )
            response.raise_for_status()
            
            result = response.json()
            content = result['choices'][0]['message']['content']
            
            # Extract JSON from response
            parsed_data = self._extract_json_from_response(content)
            return parsed_data
            
        except Exception as e:
            logger.error(f"DeepSeek API error: {e}")
            raise
    
    def _query_ollama(self, prompt: str) -> Optional[Dict]:
        """Query local Ollama instance."""
        
        data = {
            'model': self.model,
            'prompt': prompt,
            'stream': False,
            'format': 'json',
            'options': {
                'temperature': 0.1,
                'top_p': 0.9
            }
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=data,
                timeout=300  # Increased to 5 minutes for CV parsing
            )
            response.raise_for_status()
            
            result = response.json()
            content = result.get('response', '')
            
            # Parse JSON response
            parsed_data = self._extract_json_from_response(content)
            return parsed_data
            
        except requests.exceptions.Timeout:
            logger.error(f"Ollama request timed out after 300 seconds. Try a faster model like 'llama3.2:1b'")
            raise
        except Exception as e:
            logger.error(f"Ollama API error: {e}")
            raise
    
    def _extract_json_from_response(self, content: str) -> Optional[Dict]:
        """Extract and parse JSON from AI response."""
        
        try:
            # Try direct parsing first
            return json.loads(content)
        except json.JSONDecodeError:
            # Try to find JSON in markdown code blocks
            import re
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(1))
                except:
                    pass
            
            # Try to find raw JSON
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(0))
                except:
                    pass
        
        logger.error(f"Could not extract valid JSON from AI response")
        return None
    
    def _cache_profile(self, profile: Dict):
        """Cache the parsed profile to disk."""
        try:
            self.profile_cache_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Add metadata
            profile['_metadata'] = {
                'parsed_at': datetime.now().isoformat(),
                'cv_path': str(self.cv_path),
                'parser_version': '1.0'
            }
            
            with open(self.profile_cache_path, 'w', encoding='utf-8') as f:
                json.dump(profile, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Cached CV profile to {self.profile_cache_path}")
            
        except Exception as e:
            logger.error(f"Error caching profile: {e}")
    
    def get_cv_breakdown(self, profile: Optional[Dict] = None) -> Dict:
        """
        Create a detailed breakdown of the CV for analysis.
        
        Args:
            profile: Parsed CV profile (uses cached if not provided)
            
        Returns:
            Dictionary with structured CV breakdown
        """
        if profile is None:
            profile = self.cached_profile or self.get_or_parse_cv()
        
        if not profile:
            logger.warning("No profile available for breakdown")
            return {}
        
        breakdown = {
            'core_identity': {
                'name': profile.get('personal', {}).get('name', 'Unknown'),
                'location': profile.get('personal', {}).get('location', 'Unknown'),
                'summary': profile.get('summary', ''),
                'years_experience': profile.get('years_of_experience', 0)
            },
            'technical_profile': {
                'primary_skills': profile.get('primary_skills', []),
                'secondary_skills': profile.get('secondary_skills', []),
                'all_skills_count': len(profile.get('primary_skills', [])) + len(profile.get('secondary_skills', []))
            },
            'soft_competencies': profile.get('soft_skills', []),
            'career_trajectory': {
                'primary_roles': profile.get('primary_job_titles', []),
                'acceptable_roles': profile.get('acceptable_job_titles', []),
                'experience_details': profile.get('experience', []),
                'career_level': self._determine_career_level(profile)
            },
            'education_credentials': {
                'degrees': profile.get('education', []),
                'certifications': profile.get('certifications', []),
                'languages': profile.get('languages', [])
            },
            'work_preferences': profile.get('work_preferences', {}),
            'search_context': {
                'preferred_industries': profile.get('work_preferences', {}).get('preferred_industries', []),
                'remote_preference': profile.get('work_preferences', {}).get('remote', False),
                'relocation_willing': profile.get('work_preferences', {}).get('relocation', False),
                'contract_types': profile.get('work_preferences', {}).get('contract_type', ['full-time'])
            }
        }
        
        logger.info(f"CV breakdown created for {breakdown['core_identity']['name']}")
        return breakdown
    
    def _determine_career_level(self, profile: Dict) -> str:
        """Determine career level based on experience."""
        years = profile.get('years_of_experience', 0)
        
        if years < 2:
            return 'junior'
        elif years < 5:
            return 'mid-level'
        elif years < 10:
            return 'senior'
        else:
            return 'lead/architect'
    
    def generate_adaptive_search_queries(self, profile: Optional[Dict] = None, max_queries: int = 20) -> List[str]:
        """
        Generate adaptive, intelligent job search queries using TinyLlama AI.
        Considers CV context, skill combinations, career level, and market relevance.
        
        Args:
            profile: Parsed CV profile (uses cached if not provided)
            max_queries: Maximum number of queries to generate
            
        Returns:
            List of optimized search queries
        """
        if profile is None:
            profile = self.cached_profile or self.get_or_parse_cv()
        
        if not profile:
            logger.warning("No profile available for query generation")
            return []
        
        # Get detailed CV breakdown
        breakdown = self.get_cv_breakdown(profile)
        
        # Use AI to generate adaptive queries
        logger.info("Generating adaptive search queries using AI...")
        
        prompt = f"""Based on this CV profile, generate {max_queries} highly effective job search queries for job boards and search engines.

CV PROFILE BREAKDOWN:
- Name: {breakdown['core_identity']['name']}
- Location: {breakdown['core_identity']['location']}
- Experience Level: {breakdown['career_trajectory']['career_level']} ({breakdown['core_identity']['years_experience']} years)
- Summary: {breakdown['core_identity']['summary'][:200]}

PRIMARY SKILLS: {', '.join(breakdown['technical_profile']['primary_skills'][:8])}
SECONDARY SKILLS: {', '.join(breakdown['technical_profile']['secondary_skills'][:8])}

PRIMARY JOB TITLES: {', '.join(breakdown['career_trajectory']['primary_roles'][:5])}
ACCEPTABLE ROLES: {', '.join(breakdown['career_trajectory']['acceptable_roles'][:5])}

WORK PREFERENCES:
- Remote: {breakdown['search_context']['remote_preference']}
- Willing to relocate: {breakdown['search_context']['relocation_willing']}
- Contract types: {', '.join(breakdown['search_context']['contract_types'])}
- Preferred industries: {', '.join(breakdown['search_context']['preferred_industries'][:5]) if breakdown['search_context']['preferred_industries'] else 'Any'}

REQUIREMENTS:
1. Create diverse queries mixing job titles, skills, locations
2. Include experience level keywords when relevant (junior, senior, lead, etc.)
3. Consider remote vs on-site preferences
4. Mix broad and specific queries for better coverage
5. Include skill combinations that are commonly sought together
6. Consider both exact job titles and broader role categories
7. Include location-specific queries for Germany/German market
8. Add queries for specialized niches within the expertise

OUTPUT FORMAT:
Return ONLY a JSON array of strings, each string is one search query.
Example: ["Python Backend Developer Germany", "Senior Django Engineer remote", "Full Stack Developer Berlin"]

Do not include explanations, just the JSON array."""

        try:
            if self.provider == 'ollama':
                queries = self._generate_queries_with_ollama(prompt)
            elif self.provider == 'deepseek':
                queries = self._generate_queries_with_deepseek(prompt)
            else:
                logger.warning(f"Unknown AI provider: {self.provider}, falling back to basic queries")
                return self.generate_basic_search_queries(profile)
            
            if queries and len(queries) > 0:
                logger.info(f"Generated {len(queries)} adaptive search queries using AI")
                return queries[:max_queries]
            else:
                logger.warning("AI query generation failed, falling back to basic queries")
                return self.generate_basic_search_queries(profile)
                
        except Exception as e:
            logger.error(f"Error generating adaptive queries: {e}")
            logger.info("Falling back to basic query generation")
            return self.generate_basic_search_queries(profile)
    
    def _generate_queries_with_ollama(self, prompt: str) -> List[str]:
        """Generate queries using Ollama (TinyLlama)."""
        data = {
            'model': self.model,
            'prompt': prompt,
            'stream': False,
            'format': 'json',
            'options': {
                'temperature': 0.7,  # Higher for more creative queries
                'top_p': 0.9,
                'num_predict': 1000
            }
        }
        
        try:
            logger.info(f"Querying Ollama ({self.model}) for adaptive search queries...")
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=data,
                timeout=120  # 2 minutes timeout
            )
            response.raise_for_status()
            
            result = response.json()
            content = result.get('response', '')
            
            # Parse the JSON array
            queries = self._extract_query_list(content)
            return queries
            
        except Exception as e:
            logger.error(f"Ollama query generation error: {e}")
            raise
    
    def _generate_queries_with_deepseek(self, prompt: str) -> List[str]:
        """Generate queries using DeepSeek API."""
        if not self.api_key:
            logger.error("DeepSeek API key not found")
            raise ValueError("DeepSeek API key required")
        
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'model': self.model,
            'messages': [
                {
                    'role': 'system',
                    'content': 'You are an expert job search strategist and recruiter. Generate effective job search queries.'
                },
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'temperature': 0.7,
            'max_tokens': 1000
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=data,
                timeout=60
            )
            response.raise_for_status()
            
            result = response.json()
            content = result['choices'][0]['message']['content']
            
            queries = self._extract_query_list(content)
            return queries
            
        except Exception as e:
            logger.error(f"DeepSeek query generation error: {e}")
            raise
    
    def _extract_query_list(self, content: str) -> List[str]:
        """Extract list of queries from AI response."""
        import re
        
        try:
            # Try direct JSON parsing
            queries = json.loads(content)
            if isinstance(queries, list):
                return [q.strip() for q in queries if isinstance(q, str) and q.strip()]
        except:
            pass
        
        # Try to find JSON array in response
        json_match = re.search(r'\[(.*?)\]', content, re.DOTALL)
        if json_match:
            try:
                queries = json.loads(json_match.group(0))
                if isinstance(queries, list):
                    return [q.strip() for q in queries if isinstance(q, str) and q.strip()]
            except:
                pass
        
        # Try to extract quoted strings
        quoted_strings = re.findall(r'"([^"]+)"', content)
        if quoted_strings:
            return [q.strip() for q in quoted_strings if len(q.strip()) > 5]
        
        logger.warning("Could not extract query list from AI response")
        return []
    
    def generate_basic_search_queries(self, profile: Optional[Dict] = None) -> List[str]:
        """
        Generate basic job search queries (fallback method).
        
        Args:
            profile: Parsed CV profile (uses cached if not provided)
            
        Returns:
            List of search queries
        """
        if profile is None:
            profile = self.cached_profile or self.get_or_parse_cv()
        
        if not profile:
            logger.warning("No profile available for query generation")
            return []
        
        queries = []
        
        # Primary job titles
        primary_titles = profile.get('primary_job_titles', [])
        for title in primary_titles[:5]:  # Limit to top 5
            queries.append(f"{title} jobs Germany")
            queries.append(f"{title} remote")
        
        # Skill-based queries
        primary_skills = profile.get('primary_skills', [])[:3]  # Top 3 skills
        for skill in primary_skills:
            queries.append(f"{skill} developer jobs Germany")
        
        # Acceptable related roles
        acceptable_titles = profile.get('acceptable_job_titles', [])
        for title in acceptable_titles[:3]:  # Limit to top 3
            queries.append(f"{title} jobs Germany")
        
        # Combination queries
        if primary_skills and primary_titles:
            queries.append(f"{primary_skills[0]} {primary_titles[0]} Germany")
        
        logger.info(f"Generated {len(queries)} basic search queries")
        return queries
    
    def generate_search_queries(self, profile: Optional[Dict] = None) -> List[str]:
        """
        Generate search queries (uses adaptive AI method by default).
        
        Args:
            profile: Parsed CV profile (uses cached if not provided)
            
        Returns:
            List of search queries
        """
        # Try adaptive AI-based generation first
        if self.ai_config.get('cv_parsing', {}).get('enabled', True):
            try:
                return self.generate_adaptive_search_queries(profile)
            except Exception as e:
                logger.warning(f"Adaptive query generation failed: {e}")
        
        # Fallback to basic method
        return self.generate_basic_search_queries(profile)
