import torch
from config_presets import SRSMConfigPresets
from model import SRSMForLM

print("Testing SRSM v2.0...")

# Create tiny model
config = SRSMConfigPresets.tiny()
model = SRSMForLM(config, vocab_size=1000)
print(f"✓ Model: {model.model.get_num_params():,} params")

# Test forward
input_ids = torch.randint(0, 1000, (2, 32))
labels = torch.randint(0, 1000, (2, 32))
output = model(input_ids, labels=labels)
print(f"✓ Forward: loss={output['loss'].item():.4f}")

# Test generation
from generation import generate_with_sampling
gen = generate_with_sampling(model, input_ids[:1], max_new_tokens=10, device='cpu')
print(f"✓ Generation: {gen.shape}")

print("\n🎉 All tests passed!")
