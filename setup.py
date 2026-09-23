from setuptools import setup, find_packages

setup(
    name="SRSMv2",
    version="2.0.0",
    description="Semantic Renewal Sequential Model - Transformer alternative with O(kN) complexity",
    author="SRSM Research Team",
    packages=find_packages(),
    install_requires=[
        "torch>=2.0.0",
        "numpy>=1.20.0",
        "matplotlib>=3.0.0",
    ],
    python_requires=">=3.8",
)
