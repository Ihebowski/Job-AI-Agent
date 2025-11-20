# Enhanced CV Parser - Adaptive Job Search

## Overview

The CV parser has been significantly enhanced with two major features:

1. **Detailed CV Breakdown** - Comprehensive analysis and structuring of CV information
2. **Adaptive Search Query Generation** - AI-powered (TinyLlama) intelligent job search query creation

## What's New

### 1. CV Breakdown (`get_cv_breakdown()`)

Transforms a parsed CV into a structured breakdown with these components:

#### Core Identity
- Name, location, professional summary
- Years of experience and career level classification

#### Technical Profile
- Primary skills (main technical competencies)
- Secondary skills (additional tools and frameworks)
- Total skill count

#### Soft Competencies
- Communication, leadership, problem-solving, etc.

#### Career Trajectory
- Primary job titles (roles held or best fit)
- Acceptable job titles (related roles where skills transfer)
- Detailed experience history
- Career level (junior/mid-level/senior/lead)

#### Education & Credentials
- Degrees and institutions
- Certifications
- Languages and proficiency levels

#### Work Preferences
- Remote work preference
- Relocation willingness
- Preferred contract types
- Industry preferences

### 2. Adaptive Search Query Generation

Instead of basic template-based queries, the system now uses **TinyLlama AI** to generate intelligent, contextual search queries.

#### How It Works

1. **CV Analysis**: Analyzes the complete CV breakdown
2. **Context Building**: Considers:
   - Career level and experience
   - Skill combinations that work together
   - Job market trends
   - Location preferences
   - Remote vs on-site preferences
3. **AI Generation**: Uses TinyLlama to create diverse, targeted queries
4. **Optimization**: Generates queries that balance broad reach with specificity

#### Example Output

**Before (Basic Queries):**
```
- Python developer jobs Germany
- Python developer remote
- JavaScript developer jobs Germany
- Backend Developer jobs Germany
```

**After (Adaptive AI Queries):**
```
- Senior Python Backend Developer Berlin English
- Django REST API Developer remote Germany
- Full Stack Python JavaScript Engineer Munich
- Cloud Architecture Python AWS Berlin startup
- Python Django PostgreSQL developer German tech
- Backend Engineer Python microservices remote
- Senior Software Engineer Python Kubernetes Germany
- API Development Python FastAPI Berlin English speaking
```

#### Key Improvements

✅ **Contextual**: Considers your full profile, not just keywords  
✅ **Creative**: Finds skill combinations you might not think of  
✅ **Market-Aware**: Uses terminology that recruiters actually search for  
✅ **Experience-Matched**: Includes appropriate seniority levels  
✅ **Location-Smart**: Balances local and remote opportunities  
✅ **Language-Aware**: Considers language requirements for international jobs

## Configuration

### Enable Adaptive Search

In `config/config.json`:

```json
{
  "ai_integration": {
    "provider": "ollama",
    "ollama": {
      "enabled": true,
      "base_url": "http://localhost:11434",
      "model": "tinyllama"
    },
    "cv_parsing": {
      "enabled": true,
      "extract_skills": true,
      "match_job_titles": true,
      "analyze_experience": true
    }
  }
}
```

### Prerequisites

1. **Install Ollama**:
   ```bash
   # Download from https://ollama.ai
   # Or on Windows: winget install Ollama.Ollama
   ```

2. **Pull TinyLlama**:
   ```bash
   ollama pull tinyllama
   ```

3. **Start Ollama**:
   ```bash
   ollama serve
   ```

## Usage

### Via Test Script

```bash
python test_cv_adaptive_search.py
```

This will:
- Test CV breakdown functionality
- Generate basic queries
- Generate adaptive AI queries
- Compare both approaches
- Show detailed analysis

### In Your Code

```python
from cv_parser import CVParser

# Initialize
config = load_config()
cv_parser = CVParser(config)

# Get CV profile
profile = cv_parser.get_or_parse_cv()

# Get detailed breakdown
breakdown = cv_parser.get_cv_breakdown(profile)
print(f"Career Level: {breakdown['career_trajectory']['career_level']}")
print(f"Primary Skills: {breakdown['technical_profile']['primary_skills']}")

# Generate adaptive queries
queries = cv_parser.generate_adaptive_search_queries(profile, max_queries=20)

# Use queries for job discovery
for query in queries:
    print(f"Searching: {query}")
    # ... your search logic
```

### Main Application

The main application (`src/main.py`) automatically uses adaptive queries when:
- CV parsing is enabled
- AI integration is configured
- A valid CV profile exists

The system will:
1. Parse your CV on first run
2. Generate 15-20 adaptive queries
3. Use these for SerpAPI searches
4. Use prioritized queries for job board searches

## API Reference

### `get_cv_breakdown(profile: Optional[Dict] = None) -> Dict`

Creates a detailed structured breakdown of CV information.

**Returns:**
```python
{
    'core_identity': {...},
    'technical_profile': {...},
    'soft_competencies': [...],
    'career_trajectory': {...},
    'education_credentials': {...},
    'work_preferences': {...},
    'search_context': {...}
}
```

### `generate_adaptive_search_queries(profile: Optional[Dict] = None, max_queries: int = 20) -> List[str]`

Generates AI-powered adaptive search queries.

**Parameters:**
- `profile`: CV profile dict (uses cached if None)
- `max_queries`: Maximum queries to generate (default: 20)

**Returns:** List of optimized search query strings

### `generate_basic_search_queries(profile: Optional[Dict] = None) -> List[str]`

Generates basic template-based queries (fallback method).

**Returns:** List of basic search query strings

## Integration with Discovery

The `discovery.py` module has been enhanced to use adaptive queries:

### Job Board Search
```python
# Automatically uses CV-based adaptive queries
discovery.discover_from_job_boards(
    search_queries=adaptive_queries,
    max_results_per_query=20
)
```

### Query Prioritization
Queries are automatically prioritized based on job board characteristics:
- **LinkedIn**: Prefers senior/leadership queries
- **Indeed**: Prefers entry/mid-level queries  
- **WeAreDevelopers**: Prefers technical/developer queries
- **StepStone**: Prefers German-specific queries

### SerpAPI Integration
```python
# Uses CV-generated adaptive queries
# Fallback to basic queries if CV not available
discovery.run_discovery_cycle()
```

## Performance

### Generation Time
- **Basic Queries**: < 1 second
- **Adaptive Queries (TinyLlama)**: 30-60 seconds
  - Queries are generated once per session
  - Cached for subsequent use
  - Worth the wait for better results!

### Resource Usage
- **CPU**: Moderate (TinyLlama is lightweight)
- **Memory**: ~1-2 GB during generation
- **GPU**: Optional (NVIDIA MX130 with 2GB works with CPU fallback)

## Troubleshooting

### Ollama Not Connecting
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama
ollama serve
```

### TinyLlama Not Found
```bash
# List installed models
ollama list

# Install TinyLlama
ollama pull tinyllama
```

### Slow Generation
- **Normal**: 30-60 seconds for 15-20 queries
- **Too slow**: Consider using a faster model like `llama3.2:1b`
- **Update config**: Change `model: "tinyllama"` to `model: "llama3.2:1b"`

### Fallback Behavior
If AI generation fails, the system automatically falls back to basic query generation. Check logs for details.

## Benefits

### For Job Seekers

1. **Better Matches**: More relevant job listings
2. **Wider Coverage**: Discovers opportunities you might miss
3. **Time Saving**: Automated intelligent search strategy
4. **Market Insights**: Learns what terms employers use

### For the System

1. **Higher Hit Rate**: More job postings discovered per query
2. **Better Diversity**: Queries cover different aspects of your profile
3. **Adaptive**: Considers your unique combination of skills
4. **Context-Aware**: Understands career level and preferences

## Examples

### Example 1: Entry-Level Developer

**CV**: 1 year Python, Django, basic JavaScript, seeking junior role

**Adaptive Queries:**
```
- Junior Python Developer entry level Germany
- Django Developer trainee Berlin English
- Python Backend Intern remote opportunities
- Graduate Software Developer Python Germany
- Junior Full Stack Python JavaScript Berlin
```

### Example 2: Senior Engineer

**CV**: 8 years, Python, AWS, Kubernetes, team lead experience

**Adaptive Queries:**
```
- Senior Python Engineer AWS Kubernetes Germany
- Lead Backend Developer Python microservices Berlin
- Principal Engineer Python cloud architecture Munich
- Staff Software Engineer Python distributed systems
- Senior DevOps Python Kubernetes remote Germany
- Technical Lead Python team management Berlin
```

### Example 3: Career Transition

**CV**: 5 years IT Support, learning Python, seeking developer role

**Adaptive Queries:**
```
- Junior Python Developer IT background Germany
- Career change developer Python support experience
- Entry Python Engineer technical support Berlin
- Associate Developer Python IT professional
- Python Automation Engineer support specialist
```

## Next Steps

1. **Run the test**: `python test_cv_adaptive_search.py`
2. **Review your CV**: Check `data/cv_profile.json` is accurate
3. **Run main agent**: `python src/main.py` to see it in action
4. **Monitor logs**: Check `logs/` for query performance
5. **Iterate**: Update CV profile to improve query generation

## Support

For issues or questions:
- Check logs in `logs/` directory
- Review `test_cv_adaptive_search.py` output
- Verify Ollama is running: `ollama serve`
- Ensure TinyLlama is installed: `ollama list`
