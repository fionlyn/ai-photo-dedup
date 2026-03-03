<p align="center">
  <img src="assets/logo.png" width="120" alt="ai-photo-dedup logo" />
</p>

<h1 align="center">📸 AI Photo Dedup</h1>

<p align="center">
  <strong>AI-Powered Duplicate & Similar Photo Cleaner</strong><br/>
  Find and remove duplicate/near-duplicate photos using perceptual hashing + deep learning
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#usage">Usage</a> •
  <a href="#how-it-works">How It Works</a> •
  <a href="#benchmarks">Benchmarks</a> •
  <a href="#contributing">Contributing</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.9+-blue.svg" alt="Python" />
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License" />
  <img src="https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-lightgrey.svg" alt="Platform" />
</p>

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🧠 **Dual Engine** | Perceptual Hash (fast) + CLIP Embedding (accurate) |
| 🖼️ **Smart Grouping** | Clusters similar photos into groups, picks the best quality |
| ⚡ **Blazing Fast** | Scans 10,000+ photos in under 60 seconds (hash mode) |
| 🎯 **Adjustable Sensitivity** | Fine-tune similarity threshold from exact duplicates to "looks similar" |
| 🗂️ **Safe by Default** | Moves duplicates to trash — never deletes permanently |
| 🖥️ **Multiple Interfaces** | CLI, Web UI (Gradio), and Python API |
| 📱 **EXIF Aware** | Considers EXIF metadata for smarter dedup decisions |
| 🔌 **Extensible** | Plugin system for custom similarity backends |

## 📸 Screenshots

<p align="center">
  <img src="assets/demo-cli.gif" width="600" alt="CLI Demo" />
</p>

<p align="center">
  <img src="assets/demo-webui.png" width="600" alt="Web UI" />
</p>

## 🚀 Quick Start

### Install

```bash
pip install ai-photo-dedup
```

Or install from source:

```bash
git clone https://github.com/fionlyn/ai-photo-dedup.git
cd ai-photo-dedup
pip install -e ".[all]"
```

### Basic Usage

```bash
# Scan a folder for duplicates (fast hash mode)
ai-photo-dedup scan ~/Pictures

# Use AI mode for near-duplicate detection
ai-photo-dedup scan ~/Pictures --engine clip

# Interactive review — see groups before deleting
ai-photo-dedup scan ~/Pictures --interactive

# Launch Web UI
ai-photo-dedup web
```

### One-Liner: Clean Up Right Now

```bash
# Preview what would be cleaned (dry run)
ai-photo-dedup scan ~/Pictures --engine hybrid --dry-run

# Actually clean (moves to trash)
ai-photo-dedup scan ~/Pictures --engine hybrid --clean
```

## 📖 Usage

### CLI Reference

```
ai-photo-dedup scan [OPTIONS] DIRECTORY

Options:
  --engine [hash|clip|hybrid]   Similarity engine (default: hash)
  --threshold FLOAT             Similarity threshold 0.0-1.0 (default: 0.95)
  --clean                       Move duplicates to trash
  --dry-run                     Preview only, don't move files
  --interactive                 Review groups interactively
  --output FILE                 Export report as JSON/CSV
  --recursive / --no-recursive  Scan subdirectories (default: recursive)
  --min-size TEXT               Minimum file size (e.g., "100KB")
  --exclude-dir TEXT            Directories to exclude
  --workers INT                 Parallel workers (default: CPU count)
  --help                        Show this message
```

### Python API

```python
from ai_photo_dedup import PhotoDedup

dedup = PhotoDedup(engine="hybrid", threshold=0.92)
groups = dedup.scan("/path/to/photos")

for group in groups:
    print(f"Group: {len(group.photos)} similar photos")
    print(f"  Best: {group.best.path} (score: {group.best.quality_score:.2f})")
    for dup in group.duplicates:
        print(f"  Dup:  {dup.path} (similarity: {dup.similarity:.2f})")

# Clean duplicates (move to trash)
dedup.clean(groups)
```

### Web UI

```bash
ai-photo-dedup web --port 7860
```

Opens a Gradio-based web interface at `http://localhost:7860` where you can:
- Drag & drop folders
- Visually compare duplicate groups
- Select which photos to keep
- One-click cleanup

## 🧠 How It Works

### Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  File        │────▶│  Engine      │────▶│  Grouping   │
│  Scanner     │     │  Pipeline    │     │  & Ranking   │
└─────────────┘     └──────────────┘     └─────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
        ┌──────────┐ ┌──────────┐ ┌──────────┐
        │  pHash   │ │  CLIP    │ │  Hybrid  │
        │  Engine  │ │  Engine  │ │  Engine  │
        └──────────┘ └──────────┘ └──────────┘
```

### Three Engines

| Engine | Speed | Accuracy | Best For |
|--------|-------|----------|----------|
| **hash** | ⚡⚡⚡ | ★★★☆☆ | Exact & near-exact duplicates |
| **clip** | ⚡ | ★★★★★ | Semantically similar photos |
| **hybrid** | ⚡⚡ | ★★★★☆ | Best balance (recommended) |

1. **Hash Engine**: Uses pHash (perceptual hash) + dHash + aHash. Compares image fingerprints via Hamming distance. Lightning fast, catches resized/compressed copies.

2. **CLIP Engine**: Uses OpenAI CLIP model to generate semantic embeddings. Catches photos that "look the same" even with different crops, filters, or angles.

3. **Hybrid Engine** (default for `--clean`): First pass with hash (fast filter), second pass with CLIP (accurate verification). Best of both worlds.

### Quality Scoring

When duplicates are found, the system picks the "best" photo to keep based on:

- 📐 **Resolution** — higher is better
- 📊 **File size** — larger usually means better quality
- 🎨 **Color depth** — more bits = more detail
- 📅 **EXIF data completeness** — originals have richer metadata
- 🔍 **Sharpness** — Laplacian variance for blur detection

## ⚡ Benchmarks

Tested on MacBook Pro M2, 16GB RAM:

| Photos | Hash Engine | CLIP Engine | Hybrid Engine |
|--------|------------|-------------|---------------|
| 1,000 | 3s | 45s | 12s |
| 5,000 | 14s | 3m 20s | 52s |
| 10,000 | 28s | 6m 45s | 1m 40s |
| 50,000 | 2m 15s | 33m | 8m 30s |

## 🔧 Configuration

Create `~/.ai-photo-dedup.toml`:

```toml
[default]
engine = "hybrid"
threshold = 0.93
recursive = true
workers = 8
trash_dir = "~/.Trash"  # or custom directory

[engines.clip]
model = "ViT-B/32"       # or ViT-L/14 for higher accuracy
batch_size = 32
device = "auto"           # auto, cpu, cuda, mps

[engines.hash]
hash_size = 16            # larger = more sensitive
algorithms = ["phash", "dhash"]

[quality]
prefer_raw = true
prefer_original_name = true
min_resolution = [800, 600]
```

## 🤝 Contributing

We love contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

```bash
# Development setup
git clone https://github.com/fionlyn/ai-photo-dedup.git
cd ai-photo-dedup
pip install -e ".[dev]"

# Run tests
pytest

# Run linting
ruff check .
```

### Roadmap

- [x] Perceptual hash engine
- [x] CLIP embedding engine
- [x] Hybrid engine
- [x] CLI interface
- [x] Web UI (Gradio)
- [ ] GPU acceleration for CLIP
- [ ] Apple Photos / Google Photos integration
- [ ] Duplicate video detection
- [ ] Mobile app (React Native)
- [ ] Cloud storage support (S3, GCS)

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

## 🌟 Star History

If this project saved your disk space, give it a ⭐!

---

<p align="center">
  Made with ❤️ by the AI Photo Dedup community
</p>

## 🔥 Why AI Photo Dedup?

| Pain Point | Our Solution |
|------------|-------------|
| "I have 50GB of photos and half are duplicates" | Scan 10K+ photos in under 60 seconds |
| "Some duplicates have different sizes/filters" | CLIP AI catches semantically similar photos |
| "I'm afraid of losing the wrong photo" | Safe-by-default: trash, never delete |
| "I just want it to work" | One command: `ai-photo-dedup scan ~/Pictures --clean` |
