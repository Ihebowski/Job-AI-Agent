# Free Local AI Setup with Ollama

## What is Ollama?

Ollama is a **100% free** tool that runs AI models locally on your computer. No API keys, no costs, no internet required after initial download.

## Installation Steps

### Step 1: Install Ollama

**Windows:**
1. Download from: https://ollama.com/download
2. Run the installer
3. Ollama will start automatically in the background

**Verify Installation:**
```powershell
ollama --version
```

### Step 2: Pull a Free AI Model

Choose one based on your hardware:

#### **Option A: Qwen 2.5 (7B) - RECOMMENDED**
Best balance of speed and quality, works on most PCs.
```powershell
ollama pull qwen2.5:7b
```
- Size: ~4.7 GB
- RAM needed: 8 GB
- Speed: Fast
- Quality: Excellent for job matching

#### **Option B: Llama 3.2 (3B) - Lighter**
Faster, works on lower-end hardware.
```powershell
ollama pull llama3.2:3b
```
- Size: ~2 GB
- RAM needed: 4 GB
- Speed: Very fast
- Quality: Good enough

#### **Option C: Mistral (7B) - Alternative**
Good general-purpose model.
```powershell
ollama pull mistral:7b
```
- Size: ~4.1 GB
- RAM needed: 8 GB
- Speed: Fast
- Quality: Very good

#### **Option D: DeepSeek R1 (8B) - If you want DeepSeek specifically**
```powershell
ollama pull deepseek-r1:8b
```
- Size: ~4.9 GB
- RAM needed: 8 GB
- Speed: Fast
- Quality: Excellent

### Step 3: Test the Model

```powershell
ollama run qwen2.5:7b
```

Type a test message:
```
>>> Hello, can you help me analyze a CV?
```

Press `Ctrl+D` or type `/bye` to exit.

### Step 4: Update Configuration

The config is already updated to use Ollama! Just make sure the model name matches what you pulled:

**In `config/config.json`:**
```json
"ai_integration": {
  "provider": "ollama",
  "ollama": {
    "enabled": true,
    "base_url": "http://localhost:11434",
    "model": "qwen2.5:7b"
  }
}
```

**Change model name if you chose a different one:**
- `"qwen2.5:7b"` - Default (recommended)
- `"llama3.2:3b"` - Lighter option
- `"mistral:7b"` - Alternative
- `"deepseek-r1:8b"` - DeepSeek version

### Step 5: Run Your Job Agent

```powershell
# Parse CV
python src/main.py --parse-cv

# Full run
python src/main.py --run
```

## Hardware Requirements

### Minimum (for 3B models):
- **RAM**: 4 GB free
- **Storage**: 5 GB free
- **CPU**: Any modern processor

### Recommended (for 7B models):
- **RAM**: 8 GB free
- **Storage**: 10 GB free
- **CPU**: Modern multi-core processor
- **GPU**: Optional but makes it 5-10x faster

### With GPU (NVIDIA):
If you have an NVIDIA GPU:
- Models run 5-10x faster
- Needs CUDA installed
- Ollama automatically uses GPU if available

## Model Comparison

| Model | Size | Speed | Quality | Best For |
|-------|------|-------|---------|----------|
| **qwen2.5:7b** | 4.7GB | Fast | Excellent | Recommended for most users |
| llama3.2:3b | 2GB | Very Fast | Good | Low-end hardware |
| mistral:7b | 4.1GB | Fast | Very Good | General purpose |
| deepseek-r1:8b | 4.9GB | Fast | Excellent | If you want DeepSeek |
| gemma2:9b | 5.5GB | Medium | Excellent | High accuracy |

## Cost Comparison

### Ollama (Local) - FREE ✅
- **Setup**: Free
- **Running**: Free (uses your electricity only)
- **Monthly**: $0
- **Limits**: None

### DeepSeek API - Paid ❌
- **Setup**: Free
- **Running**: $0.14 per 1M input tokens
- **Monthly**: ~$5-15 for active job hunting
- **Limits**: Rate limits apply

## Performance Tips

### Speed Up Processing:

1. **Use GPU if available**
   - Ollama auto-detects NVIDIA GPUs
   - No configuration needed

2. **Choose lighter model**
   - `llama3.2:3b` is 2-3x faster than 7B models
   - Still good enough for job matching

3. **Close other applications**
   - Free up RAM for the model
   - Close browser tabs, etc.

4. **Increase context window** (if needed)
   ```powershell
   ollama run qwen2.5:7b --ctx-size 8192
   ```

## Troubleshooting

### Ollama not responding:
```powershell
# Check if running
ollama list

# Restart Ollama
# Close from system tray and restart
```

### Model too slow:
```powershell
# Switch to lighter model
ollama pull llama3.2:3b

# Update config.json
"model": "llama3.2:3b"
```

### Out of memory:
- Close other applications
- Use smaller model (3B instead of 7B)
- Restart computer

### Connection refused:
```powershell
# Check Ollama is running
ollama serve
```

## Switching Between Models

You can have multiple models installed and switch between them:

```powershell
# Pull multiple models
ollama pull qwen2.5:7b
ollama pull llama3.2:3b

# See installed models
ollama list

# Test different models
ollama run qwen2.5:7b "Test message"
ollama run llama3.2:3b "Test message"
```

Then update `config.json` with your preferred model.

## Advanced: Using Better Models (if you have powerful hardware)

### For 16GB+ RAM:
```powershell
# Larger, more capable models
ollama pull qwen2.5:14b
ollama pull llama3.1:13b
```

### For 32GB+ RAM:
```powershell
# Very powerful models
ollama pull qwen2.5:32b
ollama pull llama3.1:70b
```

## Comparison: Free vs Paid

### What You Get with Free (Ollama):
✅ Unlimited usage
✅ No API keys needed
✅ Works offline
✅ No rate limits
✅ Privacy (data stays on your PC)
✅ Fast enough for job hunting

### What You Lose (vs DeepSeek API):
❌ Slightly slower (unless you have GPU)
❌ Runs on your computer (uses resources)
❌ Need to download models (one-time)

**Verdict**: For job hunting, free Ollama is MORE than enough! 🎉

## Recommended Setup for Job Hunting

```powershell
# 1. Install Ollama
# Download from: https://ollama.com/download

# 2. Pull recommended model
ollama pull qwen2.5:7b

# 3. Test it
ollama run qwen2.5:7b "Hello"

# 4. Config is already set!
# Just run your job agent
python src/main.py --parse-cv
python src/main.py --run
```

## Need Help?

Check Ollama documentation: https://ollama.com/docs

Or visit Ollama Discord: https://discord.gg/ollama
