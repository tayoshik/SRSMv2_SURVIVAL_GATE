"""
SRSM v2.0 Constants Module

Global constants and configuration defaults.
"""

# Model architecture defaults
DEFAULT_D_MODEL = 768
DEFAULT_N_LAYERS = 12
DEFAULT_N_HEADS = 12
DEFAULT_D_FF = 3072

# SRSM-specific defaults
DEFAULT_EPS_STAR = 0.05
DEFAULT_SIGMA_Q = 0.01
DEFAULT_RENEWAL_K = 32
DEFAULT_K41_ALPHA = 5.0 / 3.0
DEFAULT_LERAY_ETA = 0.05

# Training defaults
DEFAULT_LEARNING_RATE = 3e-4
DEFAULT_BATCH_SIZE = 32
DEFAULT_BLOCK_SIZE = 512

# Special tokens
PAD_TOKEN = "<pad>"
BOS_TOKEN = "<bos>"
EOS_TOKEN = "<eos>"
UNK_TOKEN = "<unk>"


if __name__ == "__main__":
    print("Constants module loaded successfully")
