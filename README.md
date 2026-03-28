# AI Newsletter

Automated weekly AI newsletter that curates, summarises, and delivers the most relevant AI developments from the past week.

## Architecture

```
Cloud Scheduler (6am Saturday)
         ↓
   Cloud Run Job
         ↓
   Orchestrator
         ↓
   1. news_curator_agent
      → Finds AI news from last 7 days
         ↓
   2. news_chooser_agent
      → Picks top 5 headlines
         ↓
   3. Parallel fetch and synthesise
      → blog_fetcher (LLM-suggested)
      → youtube_fetcher (YouTube API)
      → synthesiser_agent (LLM)
         ↓
   4. template_filler_agent
      → Fills HTML template
         ↓
   5. verifier_agent
      → Quality checks (max 2 retries)
         ↓
   6. sender (Resend API)
```

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and add your API keys:

```bash
cp .env.example .env
```

Required API keys:
- **Groq API**: Get from https://console.groq.com (FREE, no card needed)
- **YouTube API**: Get from https://console.cloud.google.com/apis/api-key
- **Resend API**: Get from https://resend.com/api-keys

### 3. Configure Subscribers

Edit `.env`:
```bash
SUBSCRIBER_EMAILS=user1@example.com,user2@example.com
```

### 4. Add Your Domain to Resend

1. Go to https://resend.com/domains
2. Add your domain (e.g., yourdomain.github.io from GitHub Pages)
3. Verify with DNS records
4. Update `.env`:
   ```bash
   NEWSLETTER_FROM_EMAIL=newsletter@yourdomain.github.io
   ```

## Usage

### Run Full Pipeline

```bash
python orchestrator.py
```

### Send Test Email

```bash
python orchestrator.py --test your@email.com
```

### Save Newsletter to HTML File

```bash
python orchestrator.py --save
```

The HTML will be saved to `output/newsletter_TIMESTAMP.html`

## Project Structure

```
.
├── orchestrator.py          # Main pipeline
├── config.py                # Configuration & constants
├── requirements.txt         # Python dependencies
├── .env                     # API keys (not in git)
├── agents/                  # LLM-based agents
│   ├── curator.py          # News discovery
│   ├── chooser.py          # Story selection
│   ├── synthesiser.py      # Content writing
│   ├── filler.py           # Template filling
│   └── verifier.py         # Quality checks
├── tools/                   # Deterministic tools
│   ├── blog_fetcher.py     # Blog suggestions (LLM)
│   ├── youtube_fetcher.py  # Video search (YouTube API)
│   ├── http_checker.py     # Link validation
│   └── sender.py           # Email sending (Resend)
└── templates/               # HTML templates
    ├── newsletter.html     # Main template
    ├── section.html        # Section template
    ├── blogs.html          # Blog links
    └── videos.html         # Video links
```

## Cost Estimate

| Service | Monthly Cost |
|---------|-------------|
| Groq API | $0 (free tier, generous limits) |
| YouTube API | $0 (free tier: 10K quota units/day) |
| Resend | $0 (free tier: 3,000 emails/month) |
| GCP (Cloud Run + Scheduler) | $0 (free tier) |

**Total: $0/month** for typical usage

## LLM Providers

The system uses OpenAI-compatible SDK, making it easy to switch between providers:

```bash
# In .env:
LLM_PROVIDER=groq    # FREE, fast
LLM_PROVIDER=openai  # Pay-as-you-go
LLM_PROVIDER=deepseek # Very cheap
```

Models available:
- Groq: `llama-3.3-70b-versatile`, `mixtral-8x7b-32768`, `gemma2-9b-it`
- OpenAI: `gpt-4o-mini`, `gpt-4o`, `gpt-4-turbo`
- DeepSeek: `deepseek-chat`

## Deployment (GCP)

### 1. Build Container

Create `Dockerfile`:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "orchestrator.py"]
```

### 2. Deploy to Cloud Run

```bash
gcloud run deploy ai-newsletter \
  --source . \
  --platform managed \
  --region us-central1 \
  --timeout 900s \
  --memory 512Mi
```

### 3. Create Cloud Scheduler

```bash
gcloud scheduler jobs create http ai-newsletter-weekly \
  --schedule "0 6 * * 6" \
  --time-zone "UTC" \
  --http-method POST \
  --uri $(gcloud run services describe ai-newsletter --format 'value(status.url)') \
  --oidc-service-account-email your-service-account@project-id.iam.gserviceaccount.com
```

### 4. Store Secrets in Secret Manager

```bash
echo -n "your_api_key" | gcloud secrets create llm-api-key --data-file=-
echo -n "your_youtube_key" | gcloud secrets create youtube-api-key --data-file=-
echo -n "your_resend_key" | gcloud secrets create resend-api-key --data-file=-
```

## Development

### Run Tests

```bash
# Test individual components
python -m agents.curator
python -m tools.blog_fetcher
python -m tools.youtube_fetcher
python -m tools.http_checker
```

## License

MIT
