"""SRSM Parameter Name Inspector"""
import torch
from model import SRSMForLM
from config_presets import SRSMConfigPresets

# Create model
config = SRSMConfigPresets.from_name('tiny')
model = SRSMForLM(config, vocab_size=16)

print("="*80)
print("SRSM v2.0 Parameter Analysis")
print("="*80)
print()

# Categorize parameters
embeddings = []
linear_weights = []
linear_biases = []
norms = []
other = []

for name, param in model.named_parameters():
    if 'embedding' in name.lower():
        embeddings.append((name, param.shape))
    elif 'weight' in name and param.dim() >= 2:
        linear_weights.append((name, param.shape))
    elif 'bias' in name:
        linear_biases.append((name, param.shape))
    elif 'norm' in name.lower() or 'ln' in name.lower():
        norms.append((name, param.shape))
    else:
        other.append((name, param.shape))

print(f"📊 Summary:")
print(f"  Embeddings: {len(embeddings)}")
print(f"  Linear weights (≥2D): {len(linear_weights)}")
print(f"  Linear biases: {len(linear_biases)}")
print(f"  Norms: {len(norms)}")
print(f"  Other: {len(other)}")
print()

print("="*80)
print("🔍 BIAS Parameters (potential gate candidates)")
print("="*80)
for name, shape in linear_biases:
    print(f"  {name:60s} {str(shape):20s}")
print()

print("="*80)
print("🔍 WEIGHT Parameters (for initialization)")
print("="*80)
for name, shape in linear_weights[:20]:
    print(f"  {name:60s} {str(shape):20s}")
if len(linear_weights) > 20:
    print(f"  ... and {len(linear_weights) - 20} more")
print()

print("="*80)
print("🎯 Key Components to Initialize")
print("="*80)

# Find attention-related params
attn_params = [(n, s) for n, s in model.named_parameters() if 'attention' in n.lower() or 'attn' in n.lower()]
print(f"\n📌 Attention parameters: {len(attn_params)}")
for name, shape in attn_params[:10]:
    print(f"  {name:60s} {str(shape):20s}")

# Find regularity-related params
reg_params = [(n, s) for n, s in model.named_parameters() if 'regularity' in n.lower() or 'monitor' in n.lower()]
print(f"\n📌 Regularity parameters: {len(reg_params)}")
for name, shape in reg_params:
    print(f"  {name:60s} {str(shape):20s}")

# Find K41-related params
k41_params = [(n, s) for n, s in model.named_parameters() if 'k41' in n.lower() or 'bias' in n.lower()]
print(f"\n📌 K41/Bias parameters: {len(k41_params)}")
for name, shape in k41_params[:10]:
    print(f"  {name:60s} {str(shape):20s}")

print()
print("="*80)
print(f"✅ Total parameters: {sum(p.numel() for p in model.parameters()):,}")
print("="*80)
