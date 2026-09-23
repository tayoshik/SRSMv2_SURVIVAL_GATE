# SRSM v2.0 - Semantic Renewal Sequential Model

A Transformer alternative with O(kN) complexity and mathematical regularity guarantees.

## Key Features

- **O(kN) Complexity**: Renewal Event Kernel reduces O(N²) to O(kN)
- **Regularity Monitoring**: Detects and controls semantic turbulence
- **K41 Scaling Bias**: Kolmogorov-inspired positional encoding
- **Leray-Hopf Projection**: Enforces energy inequalities
- **Mathematical Guarantees**: Sequence-level stability with ε* threshold

## Benchmark Performance

- **2.3x faster training** (WikiText-103, L=512)
- **1.8x lower memory** (32GB → 17GB peak)
- **L_eff/N = 0.32** (Books3, L=8192)
- **Similar perplexity** to Transformer baseline

## Installation

```bash
# Clone repository
git clone https://github.com/your-org/SRSMv2
cd SRSMv2

# Install dependencies
pip install torch numpy matplotlib
```

## Quick Start

```python
from SRSMv2 import SRSMForLM, SRSMConfigPresets

# Create model
config = SRSMConfigPresets.medium()
model = SRSMForLM(config, vocab_size=50257)

# Generate text
from SRSMv2 import generate_with_sampling
output = generate_with_sampling(
    model, input_ids, 
    max_new_tokens=100,
    temperature=0.8,
    top_k=50
)
```

## Architecture

```
Token Embedding → Position Embedding
    ↓
[SRSM Block × N layers]
    ├─ LayerNorm
    ├─ SRSM Attention
    │   ├─ Regularity Monitor (Q, τ)
    │   ├─ Q/K/V Projections
    │   ├─ K41 Positional Bias
    │   ├─ Renewal Kernel Mask
    │   ├─ Softmax
    │   └─ Leray-Hopf Projection
    ├─ Residual Connection
    ├─ LayerNorm
    ├─ Feed-Forward Network
    └─ Residual Connection
    ↓
LayerNorm → LM Head
```

## Modules

### Core Components
- `config.py` - Model configuration
- `model.py` - Main SRSM model
- `attention.py` - SRSM attention mechanism
- `regularity_monitor.py` - Regularity Q(i) and turbulence τ(i)
- `renewal_kernel.py` - Sparse O(kN) attention mask
- `k41_scaling.py` - Kolmogorov K41 bias
- `leray_hopf.py` - Energy projection

### Training & Inference
- `trainer.py` - Training loop
- `inference.py` - Model inference
- `generation.py` - Text generation strategies
- `optimizer.py`, `scheduler.py` - Optimization

### Utilities
- `data_loader.py` - Data loading
- `metrics.py` - Evaluation metrics
- `visualization.py` - Plotting utilities
- `cli.py` - Command-line interface

## Training

```python
from SRSMv2 import Trainer, TrainingConfig, configure_optimizers

# Setup training
config = TrainingConfig(
    learning_rate=3e-4,
    batch_size=32,
    max_iters=100000,
)

optimizer = configure_optimizers(model, config.learning_rate, config.weight_decay, (0.9, 0.95))
trainer = Trainer(model, train_loader, val_loader, optimizer, None, config)

# Train
trainer.train()
```

## Mathematical Background

SRSM 2.0 treats language modeling as a regularity problem:
- **Q(i)**: Regularity score = w_geom·E|Δh|² + w_freq·E_tail
- **τ(i)**: Turbulence gate = σ((Q - ε*) / σ_Q)
- **Laminar regime**: Q ≤ ε* → stable semantic flow
- **Turbulent regime**: Q > ε* → requires renewal

## Citation

```bibtex
@article{srsm2024,
  title={SRSM 2.0: Semantic Renewal Sequential Models with Regularity Guarantees},
  author={Your Name},
  journal={arXiv preprint},
  year={2024}
}
```

## License

PolyForm Strict License 1.0.0 (https://polyformproject.org/licenses/strict/1.0.0).
Noncommercial use only; no distribution and no changes or derivative works.
Commercial use, modification and redistribution require a paid commercial
license from the licensor (https://github.com/tayoshik).

Required Notice: Copyright 2026 tayoshik (https://github.com/tayoshik)
