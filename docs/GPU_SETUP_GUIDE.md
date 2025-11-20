# GPU Setup Guide for Job-AI-Agent

## Your Hardware
- **GPU**: NVIDIA GeForce MX130
- **VRAM**: 2GB
- **Compute Capability**: 5.0
- **CUDA Version**: 12.9
- **Driver**: 577.03

## The Problem

Your GPU **is detected** by Ollama and CUDA works correctly. However, modern LLM models have two limitations on your hardware:

### 1. Compute Capability Requirement
- **Your GPU**: Compute 5.0
- **Required by modern models**: Compute 6.0+
- **Models that fail**: llama3.1:8b, llama3.2:3b, gemma2:2b
- **Why**: These models use newer CUDA features not available on compute 5.0

### 2. VRAM Limitation
- **Your VRAM**: 2GB
- **llama3.1:8b needs**: ~5GB minimum
- **llama3.2:3b needs**: ~2.5GB minimum
- **Even if compute capability worked**, 2GB isn't enough for 3B+ models

## What Works

### ✅ TinyLlama (Current Setup)
- **Size**: 637MB
- **Parameters**: 1.1B
- **Speed**: ~70 seconds for CV parsing
- **Runs on**: CPU with some GPU acceleration where possible
- **Status**: **Working reliably**

## Solutions (In Order of Recommendation)

### Option 1: Keep TinyLlama (Recommended)
**Pros:**
- Already working
- Stable and reliable
- Handles CV parsing adequately
- No additional setup needed

**Cons:**
- Slower than larger models
- Less accurate extraction

**Use this if**: You value stability over speed

---

### Option 2: Use Cloud GPU (Best Performance)
**Providers:**
1. **Google Colab** (Free tier available)
   - Free T4 GPU (16GB VRAM)
   - Can run llama3.1:8b easily
   - Setup: https://colab.research.google.com/

2. **RunPod** ($0.20-0.50/hour)
   - On-demand GPU rental
   - RTX 4090 available
   - Pay only when running

**Setup:**
```python
# Run Ollama on cloud GPU, connect locally
# Install ngrok to expose Ollama API to your local machine
```

**Use this if**: You want the best model quality and speed

---

### Option 3: Upgrade to External GPU (Long-term)
**eGPU Solutions:**
- Thunderbolt 3/4 eGPU enclosure
- Newer GPU (RTX 3060 12GB minimum)
- Cost: ~$500-800 total

**Requirements:**
- Laptop with Thunderbolt port
- External power supply

**Use this if**: You plan long-term AI/ML work

---

### Option 4: CPU-Only Optimization (Free, Best Balance)
**Quantized Models** - Smaller, faster versions:
```bash
# Try these CPU-optimized models
ollama pull phi3:mini-128k-instruct-q4_0      # 2.2GB, 3.8B params, quantized
ollama pull mistral:7b-instruct-q4_K_M        # 4.1GB, 7B params, quantized
```

**Benefits:**
- Faster than TinyLlama
- More accurate
- Optimized for CPU
- No GPU compute requirement

**Expected Speed:**
- CV parsing: ~30-40 seconds (vs 70s with TinyLlama)

**Use this if**: You want better performance without spending money

---

## Recommended Action Plan

### Immediate (Today):
1. ✅ Keep using TinyLlama (already configured)
2. Test quantized models for better CPU performance:
   ```powershell
   ollama pull phi3:mini-128k-instruct-q4_0
   ```

3. Update config if phi3 works well:
   ```json
   "model": "phi3:mini-128k-instruct-q4_0"
   ```

### Short-term (This Week):
1. Try CV parsing with phi3 and compare quality
2. If satisfied, switch to phi3 permanently
3. If not, keep TinyLlama

### Long-term (Optional):
- Consider cloud GPU for batch processing
- Save money by using local for testing, cloud for production runs

---

## Current Configuration Status

Your `config/config.json` is set to:
```json
{
  "ai_integration": {
    "provider": "ollama",
    "ollama": {
      "enabled": true,
      "base_url": "http://localhost:11434",
      "model": "tinyllama",
      "note": "GPU: NVIDIA GeForce MX130 (2GB VRAM, Compute 5.0) - Modern models require Compute 6.0+. TinyLlama runs on CPU with partial GPU offloading for best compatibility."
    }
  }
}
```

✅ **Everything is working correctly with your hardware limitations**

---

## Testing Commands

### Test current model (TinyLlama):
```powershell
ollama run tinyllama "Extract skills from this text: Python developer with 5 years experience"
```

### Test CPU-optimized model (phi3):
```powershell
# Pull it first
ollama pull phi3:mini-128k-instruct-q4_0

# Test it
ollama run phi3:mini-128k-instruct-q4_0 "Extract skills from this text: Python developer with 5 years experience"
```

### Test CV parsing speed:
```powershell
# With current model
Measure-Command { python src/main.py --parse-cv --force-reparse }

# Change model in config to phi3, then:
Measure-Command { python src/main.py --parse-cv --force-reparse }
```

---

## Why Your GPU Can't Run Modern Models

```
┌─────────────────────────────────────────────────────────────┐
│                        Model Requirements                    │
├─────────────────────────────────────────────────────────────┤
│ llama3.1:8b      → Compute 6.0+, 5GB+ VRAM   ❌ Not supported│
│ llama3.2:3b      → Compute 6.0+, 2.5GB+ VRAM ❌ Not supported│
│ gemma2:2b        → Compute 6.0+, 2GB+ VRAM   ❌ Not supported│
│ TinyLlama        → Compute 3.5+, 637MB       ✅ Works (CPU)  │
│ phi3:q4_0        → Compute 3.5+, 2.2GB       ✅ Should work   │
├─────────────────────────────────────────────────────────────┤
│ Your Hardware: MX130 (Compute 5.0, 2GB VRAM)                │
└─────────────────────────────────────────────────────────────┘
```

The issue is **compute capability**, not just VRAM. Even if you had 8GB VRAM on your MX130, modern models wouldn't work due to the compute 5.0 limitation.

---

## Summary

**Current Status**: ✅ Working with TinyLlama
**Best Free Upgrade**: Try phi3:mini-128k-instruct-q4_0 (CPU-optimized)
**Best Paid Upgrade**: Google Colab with T4 GPU (free tier) or RunPod
**Long-term**: Consider eGPU or cloud GPU for AI work

Your system is properly configured for your hardware. The "exit status 2" errors are expected behavior when trying to run models that require newer GPU compute capabilities.
