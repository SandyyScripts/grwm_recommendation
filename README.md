# GRWM - AI Wardrobe Styling Assistant 👔

AI-powered wardrobe assistant that analyzes clothes and recommends outfits using LLM reasoning.

## Features

- 📸 **Vision Analysis** - OpenAI GPT-4o analyzes clothing images
- 🧠 **Smart Memory** - Supermemory stores wardrobe semantically
- 🤖 **LLM Recommendations** - GPT reasons about colors, styles, occasions
- 📁 **Export Outfits** - Copies recommended clothes to folder

---

## Quick Start

### 1. Setup

```bash
git clone https://github.com/yourusername/grwm-recommendation.git
cd grwm-recommendation

python -m venv venv
source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
# Edit .env with your API keys
```

### 2. Add Your Clothes

Create an `images/` folder and add your clothing photos:
```bash
mkdir images
# Copy your .heic/.jpg/.png clothing photos to images/
```

---

## Commands

### Step 1: Upload Wardrobe

Analyze all images and store in Supermemory:

```bash
python upload_wardrobe.py --user yourname
```

Options:
- `--user`, `-u` : Username (required)
- `--dir`, `-d` : Image folder (default: `images/`)

### Step 2: Test Supermemory

Verify your wardrobe is stored correctly:

```bash
# Run all test queries
python test_supermemory.py --user yourname

# Run custom query
python test_supermemory.py --user yourname --query "blue formal shirt"
```

### Step 3: Get Smart Recommendations

Use LLM to pick the best outfit:

```bash
# By occasion
python smart_outfit.py --user yourname --occasion office
python smart_outfit.py --user yourname --occasion party
python smart_outfit.py --user yourname --occasion casual
python smart_outfit.py --user yourname --occasion date

# With custom query
python smart_outfit.py --user yourname --query "going on a bike ride"
```

Options:
- `--user`, `-u` : Username (required)
- `--occasion`, `-o` : casual, formal, party, traditional, office, date, outdoor
- `--query`, `-q` : Additional context
- `--clothes-dir`, `-d` : Image folder (default: `images/`)

**Output:** Creates `outfits/<timestamp>_<occasion>/` with recommended images.

---

## API Keys

Get from:
- OpenAI: [platform.openai.com](https://platform.openai.com)
- Supermemory: [supermemory.ai](https://supermemory.ai)

---

## Project Structure

```
grwm_recommendation/
├── config.py              # Configuration
├── models.py              # Data models
├── logger.py              # Colorful logging
├── clothing_analyzer.py   # Vision API
├── memory_manager.py      # Supermemory
├── upload_wardrobe.py     # Step 1: Upload images
├── test_supermemory.py    # Step 2: Test storage
├── smart_outfit.py        # Step 3: Get recommendations ⭐
├── images/                # Your photos (gitignored)
└── outfits/               # Output (gitignored)
```

---

## How It Works

```
Images → Vision API → Supermemory → GPT (RAG) → Outfit Folder
```

1. **Upload**: Vision API extracts color, type, material
2. **Store**: Supermemory saves as searchable memories
3. **Recommend**: GPT sees full wardrobe → picks best combo
4. **Export**: Copies images to `outfits/` folder

---

## License

MIT
