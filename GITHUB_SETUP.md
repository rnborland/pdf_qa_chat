# GitHub Setup Instructions for PDF Q&A Chat

This guide helps you push this project to GitHub automatically.

## Prerequisites
- GitHub account (https://github.com)
- Git installed on your system
- GitHub CLI (optional but recommended)

## Quick Start

### Option 1: Using Git CLI (Recommended)

```bash
# Navigate to your project directory
cd c:\Users\robin\Documents\copilot\pdf_q_and_a

# Initialize git repository
git init

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit: PDF Q&A Chat application with OpenAI, FAISS semantic search, and voice interface"

# Add remote origin (replace YOUR_USERNAME and YOUR_REPO_NAME)
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git

# Push to GitHub (requires authentication)
git branch -M main
git push -u origin main
```

### Option 2: Using GitHub CLI (Fastest)

If you have GitHub CLI installed:

```bash
# Authenticate with GitHub
gh auth login

# Navigate to project
cd c:\Users\robin\Documents\copilot\pdf_q_and_a

# Initialize and create repo
git init
git add .
git commit -m "Initial commit: PDF Q&A Chat application"

# Create repo on GitHub and push
gh repo create pdf-qa-chat --source=. --remote=origin --push
```

### Option 3: Web UI (Manual)

1. Go to https://github.com/new
2. Create repository name `pdf-qa-chat`
3. Copy the commands shown after creation
4. Run them locally:
```bash
cd c:\Users\robin\Documents\copilot\pdf_q_and_a
git init
git add .
git commit -m "Initial commit: PDF Q&A Chat"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/pdf-qa-chat.git
git push -u origin main
```

## Authentication

### Using Personal Access Token (Recommended)
1. Go to GitHub Settings → Developer settings → Personal access tokens
2. Create token with `repo` scope
3. Use token as password when prompted

### Using SSH (Secure)
1. Generate SSH key: `ssh-keygen -t ed25519 -C "your_email@example.com"`
2. Add to GitHub: Settings → SSH and GPG keys
3. Use SSH URL: `git@github.com:YOUR_USERNAME/pdf-qa-chat.git`

## What Gets Ignored

The `.gitignore` file automatically excludes:
- `__pycache__/` - Python cache
- `venv/` - Virtual environment
- `.env` - API keys and secrets
- `conversation_history/` - User chat history
- `*.pdf` - PDF files to avoid large uploads

## Future Updates

After initial push, keep your repo updated:

```bash
# Make changes to your code
git add .
git commit -m "Description of changes"
git push origin main
```

## Enable Automatic Deployment

### Deploy to Streamlit Cloud (Free)
1. Go to https://streamlit.io/cloud
2. Sign in with GitHub
3. Deploy from your GitHub repository
4. Set `OPENAI_API_KEY` in Streamlit Cloud secrets

### Deploy to Heroku
Create a `Procfile`:
```
web: streamlit run app.py --logger.level=error
```

Then deploy:
```bash
heroku create your-app-name
git push heroku main
```

## Project Structure on GitHub

```
pdf-qa-chat/
├── README.md                 # Project documentation
├── requirements.txt          # Dependencies
├── .gitignore               # Files to ignore
├── app.py                   # Main Streamlit app
├── .github/
│   └── copilot-instructions.md
└── src/
    ├── pdf_processor.py      # PDF extraction & OCR
    ├── chat_engine.py        # OpenAI integration
    ├── semantic_search.py    # FAISS indexing
    ├── history_manager.py    # Conversation storage
    └── voice_interface.py    # Voice capabilities
```

## Troubleshooting

**"fatal: not a git repository"**
```bash
git init
```

**"fatal: 'origin' does not appear to be a git repository"**
```bash
git remote add origin https://github.com/YOUR_USERNAME/pdf-qa-chat.git
```

**"Permission denied (publickey)"**
- Use HTTPS instead of SSH, or
- Add SSH key to GitHub

**Large file errors**
- Files in `.gitignore` are already excluded
- If needed: `git rm --cached conversation_history/`

## Next Steps

1. Add GitHub Actions for CI/CD
2. Create releases/tags for versions
3. Add contributing guidelines
4. Set up issue templates

Happy coding! 🚀
