"""
AI Strategy Generator - Dynamic Scraping Strategy Creation
Uses DeepSeek or other LLMs to analyze websites and generate custom scraping strategies.
"""

import json
import os
from typing import Dict, Optional
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from loguru import logger


class AIStrategyGenerator:
    """Generates scraping strategies using AI analysis of website structure."""
    
    def __init__(self, config: Dict):
        self.config = config.get('ai_integration', {})
        self.provider = self.config.get('provider', 'deepseek')
        
        # Setup API client based on provider
        if self.provider == 'deepseek':
            self.api_key = os.getenv(self.config['deepseek']['api_key_env'])
            self.base_url = self.config['deepseek']['base_url']
            self.model = self.config['deepseek']['model']
        elif self.provider == 'ollama':
            self.base_url = self.config['ollama']['base_url']
            self.model = self.config['ollama']['model']
        
        self.max_retries = self.config.get('strategy_generation', {}).get('max_retries', 3)
        
    def analyze_website_and_generate_strategy(self, domain: str, sample_html: str) -> Optional[Dict]:
        """
        Analyze a website's HTML structure and generate a scraping strategy.
        
        Args:
            domain: The domain name (e.g., 'indeed.com')
            sample_html: Sample HTML from a job listing page
            
        Returns:
            Dictionary containing scraping strategy with selectors
        """
        logger.info(f"Generating AI strategy for {domain}")
        
        try:
            # Extract key structural elements from HTML
            structure_info = self._analyze_html_structure(sample_html)
            
            # Create prompt for AI
            prompt = self._create_strategy_prompt(domain, structure_info, sample_html[:5000])
            
            # Query AI
            strategy = self._query_ai(prompt)
            
            if strategy:
                logger.info(f"Successfully generated strategy for {domain}")
                return strategy
            else:
                logger.warning(f"AI returned no strategy for {domain}")
                return None
                
        except Exception as e:
            logger.error(f"Error generating strategy for {domain}: {e}")
            return None
    
    def _analyze_html_structure(self, html: str) -> Dict:
        """Extract structural information from HTML."""
        soup = BeautifulSoup(html, 'lxml')
        
        structure = {
            'has_job_title_h1': bool(soup.find('h1')),
            'has_job_title_h2': bool(soup.find('h2')),
            'common_classes': [],
            'common_ids': [],
            'has_structured_data': False,
            'meta_tags': []
        }
        
        # Find common class patterns
        all_classes = []
        for tag in soup.find_all(class_=True):
            all_classes.extend(tag.get('class', []))
        
        # Count class occurrences
        class_counts = {}
        for cls in all_classes:
            cls_lower = cls.lower()
            if any(keyword in cls_lower for keyword in ['job', 'title', 'company', 'location', 'description', 'salary']):
                class_counts[cls] = class_counts.get(cls, 0) + 1
        
        # Get most common job-related classes
        structure['common_classes'] = sorted(class_counts, key=class_counts.get, reverse=True)[:10]
        
        # Check for structured data (JSON-LD)
        json_ld = soup.find('script', type='application/ld+json')
        if json_ld:
            structure['has_structured_data'] = True
        
        # Get relevant meta tags
        for meta in soup.find_all('meta'):
            if meta.get('property') or meta.get('name'):
                prop = meta.get('property') or meta.get('name')
                if any(keyword in prop.lower() for keyword in ['title', 'description', 'job']):
                    structure['meta_tags'].append({
                        'property': prop,
                        'content': meta.get('content', '')[:100]
                    })
        
        return structure
    
    def _create_strategy_prompt(self, domain: str, structure: Dict, html_sample: str) -> str:
        """Create a detailed prompt for the AI to generate scraping strategy."""
        
        prompt = f"""You are an expert web scraping strategist. Analyze the following website and generate a precise scraping strategy.

Domain: {domain}

HTML Structure Analysis:
- Has H1 tags: {structure['has_job_title_h1']}
- Has H2 tags: {structure['has_job_title_h2']}
- Has Structured Data (JSON-LD): {structure['has_structured_data']}
- Common job-related classes: {', '.join(structure['common_classes'][:5])}
- Relevant meta tags: {len(structure['meta_tags'])}

HTML Sample (first 5000 chars):
{html_sample}

Based on this HTML, generate a JSON scraping strategy with the following structure:

{{
  "type": "job_listing",
  "selectors": {{
    "title": ["selector1", "selector2", "selector3"],
    "company": ["selector1", "selector2"],
    "location": ["selector1", "selector2"],
    "description": ["selector1", "selector2"],
    "salary": ["selector1", "selector2"],
    "job_type": ["selector1", "selector2"],
    "posted_date": ["selector1", "selector2"],
    "apply_url": ["selector1", "selector2"]
  }},
  "use_playwright": true/false,
  "wait_selector": "selector to wait for if JS rendering needed",
  "pagination": {{
    "next_button": "selector for next page button",
    "page_param": "URL parameter for pagination"
  }},
  "notes": "Any important observations about the site structure"
}}

Requirements:
1. Provide multiple selector options (CSS selectors preferred) in priority order
2. Use specific selectors (classes, IDs) rather than generic tags when possible
3. Set use_playwright to true only if the page requires JavaScript rendering
4. Include JSON-LD selectors if structured data is available
5. Be precise - test selectors should match actual job listing elements

Return ONLY the JSON strategy, no explanation."""

        return prompt
    
    def _query_ai(self, prompt: str) -> Optional[Dict]:
        """Query the AI model to generate strategy."""
        
        for attempt in range(self.max_retries):
            try:
                if self.provider == 'deepseek':
                    return self._query_deepseek(prompt)
                elif self.provider == 'ollama':
                    return self._query_ollama(prompt)
                else:
                    logger.error(f"Unknown AI provider: {self.provider}")
                    return None
                    
            except Exception as e:
                logger.warning(f"AI query attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    continue
                else:
                    logger.error(f"All AI query attempts failed")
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
                    'content': 'You are an expert web scraping strategist. Generate precise, working CSS selectors for job listing extraction.'
                },
                {
                    'role': 'user',
                    'content': prompt
                }
            ],
            'temperature': 0.3,
            'max_tokens': 2000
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
            strategy = self._extract_json_from_response(content)
            return strategy
            
        except Exception as e:
            logger.error(f"DeepSeek API error: {e}")
            raise
    
    def _query_ollama(self, prompt: str) -> Optional[Dict]:
        """Query local Ollama instance."""
        
        data = {
            'model': self.model,
            'prompt': prompt,
            'stream': False,
            'format': 'json'
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=data,
                timeout=120
            )
            response.raise_for_status()
            
            result = response.json()
            content = result.get('response', '')
            
            # Parse JSON response
            strategy = self._extract_json_from_response(content)
            return strategy
            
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
        
        logger.error(f"Could not extract valid JSON from AI response: {content[:200]}")
        return None
    
    def validate_strategy(self, strategy: Dict, sample_html: str) -> bool:
        """
        Validate that a strategy can extract data from sample HTML.
        
        Args:
            strategy: The scraping strategy to validate
            sample_html: Sample HTML to test against
            
        Returns:
            True if strategy successfully extracts at least title and company
        """
        try:
            soup = BeautifulSoup(sample_html, 'lxml')
            selectors = strategy.get('selectors', {})
            
            # Check if we can find title
            title_found = False
            for selector in selectors.get('title', []):
                if soup.select_one(selector):
                    title_found = True
                    break
            
            # Check if we can find company
            company_found = False
            for selector in selectors.get('company', []):
                if soup.select_one(selector):
                    company_found = True
                    break
            
            valid = title_found and company_found
            
            if valid:
                logger.info("Strategy validation successful")
            else:
                logger.warning(f"Strategy validation failed - title_found: {title_found}, company_found: {company_found}")
            
            return valid
            
        except Exception as e:
            logger.error(f"Error validating strategy: {e}")
            return False
