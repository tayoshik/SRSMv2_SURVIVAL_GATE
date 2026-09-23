"""
SRSM v2.0 Command Line Interface

CLI for training, evaluation, and generation.
"""

import argparse
from pathlib import Path


def create_parser():
    """Create argument parser."""
    parser = argparse.ArgumentParser(description="SRSM v2.0 - Semantic Renewal Sequential Model")
    
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # Train command
    train_parser = subparsers.add_parser('train', help='Train a model')
    train_parser.add_argument('--config', type=str, default='medium', help='Model config preset')
    train_parser.add_argument('--data', type=str, required=True, help='Training data path')
    train_parser.add_argument('--output', type=str, default='checkpoints', help='Output directory')
    
    # Generate command
    gen_parser = subparsers.add_parser('generate', help='Generate text')
    gen_parser.add_argument('--checkpoint', type=str, required=True, help='Model checkpoint')
    gen_parser.add_argument('--prompt', type=str, default='', help='Input prompt')
    gen_parser.add_argument('--max-tokens', type=int, default=100, help='Max tokens to generate')
    
    # Eval command
    eval_parser = subparsers.add_parser('eval', help='Evaluate model')
    eval_parser.add_argument('--checkpoint', type=str, required=True, help='Model checkpoint')
    eval_parser.add_argument('--data', type=str, required=True, help='Evaluation data')
    
    return parser


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()
    print(f"SRSM v2.0 CLI - Command: {args.command}")
