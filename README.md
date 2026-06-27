# W3V: Web3 Music Voting with Metadata Authentication

A decentralized voting protocol for music curation on Web3 infrastructure, featuring cryptographic hash-chained metadata verification, stake-weighted participation, and reputation-based sybil resistance.

## Repository Structure

```
w3v_ieee_package/
├── w3v_simulator.py        # Python simulator (numpy only)
├── kernel/
│   └── w3v_kernel.c        # C reference implementation
├── paper/
│   ├── en/
│   │   ├── main.tex        # IEEE paper (English, camera-ready)
│   │   └── main_blind.tex  # IEEE paper (English, double-blind)
│   └── zh/
│       ├── zh_main.tex     # IEEE paper (Chinese, camera-ready)
│       └── zh_main_blind.tex # IEEE paper (Chinese, double-blind)
├── pres/
│   ├── en/slides.tex       # Presentation (English)
│   └── zh/slides.tex       # Presentation (Chinese)
├── figures/                 # Generated plots
└── README.md
```

## Key Results

| Method | Fairness | Throughput | Gas Cost |
|---|---|---|---|
| Centralized | 0.552 | 64.0 | 0 |
| Basic Web3 | 0.746 | 42.9 | 28,050 |
| Metadata Hash | 0.680 | 42.7 | 42,174 |
| **W3V Full** | **0.739** | 44.2 | 74,890 |

W3V Full achieves 33.9% higher fairness than centralized voting with full metadata integrity guarantees.

## Usage

```bash
# Python simulator
python w3v_simulator.py

# C kernel (requires OpenSSL)
cd kernel
gcc -o w3v_kernel w3v_kernel.c -lcrypto -lm
./w3v_kernel

# Compile paper (PDF)
cd paper/en
pdflatex main.tex
pdflatex main_blind.tex

# Compile Chinese paper (requires XeLaTeX + ctex)
cd paper/zh
xelatex zh_main.tex
xelatex zh_main_blind.tex
```

## Citation

```
@misc{may2024w3v,
  author = {Fernando May Fuentes},
  title = {W3V: A Decentralized Voting Protocol for Music Curation with Metadata Authentication on Web3},
  year = {2024},
}
```

## Author

Fernando May Fuentes — IPN UPIITA, Mexico City
