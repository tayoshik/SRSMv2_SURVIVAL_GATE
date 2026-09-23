"""
SRSM v2.0 Data Loader Module

Utilities for loading and processing training data.
"""

import torch
from torch.utils.data import Dataset, DataLoader
import numpy as np


class TextDataset(Dataset):
    """Simple text dataset for language modeling."""
    
    def __init__(self, data: torch.Tensor, block_size: int):
        self.data = data
        self.block_size = block_size
    
    def __len__(self):
        return len(self.data) - self.block_size
    
    def __getitem__(self, idx):
        chunk = self.data[idx:idx + self.block_size + 1]
        input_ids = chunk[:-1]
        labels = chunk[1:]
        return {
            'input_ids': input_ids,
            'labels': labels,
        }


def get_dataloaders(train_data, val_data, config):
    """Create train and validation data loaders."""
    train_dataset = TextDataset(train_data, config.block_size)
    val_dataset = TextDataset(val_data, config.block_size)
    
    train_loader = DataLoader(
        train_dataset,
        batch_size=config.batch_size,
        shuffle=True,
        num_workers=4,
        pin_memory=True,
    )
    
    val_loader = DataLoader(
        val_dataset,
        batch_size=config.batch_size,
        shuffle=False,
        num_workers=4,
        pin_memory=True,
    )
    
    return train_loader, val_loader


if __name__ == "__main__":
    print("Data loader module loaded successfully")
