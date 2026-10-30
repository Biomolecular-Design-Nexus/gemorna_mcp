# GEMORNA Examples

This directory contains legacy upstream-derived example scripts and data. Use
the supported entry points under `scripts/` and the MCP server for current
behavior; the legacy scripts still retain historical placeholders and old path
assumptions.

## Use Case Scripts

| Script | Description | Example Command |
|--------|-------------|-----------------|
| `use_case_1_cds_generation.py` | Generate coding sequences from protein sequences | `python use_case_1_cds_generation.py --protein_seq MVSKGEELFTGVVPILVELDGDVNGHKFSVSGEGEGDATYGKLTLKFICTTGKLPVPWPTLVTTLTYGVQCFSRYPDHMKQHDFFKSAMPEGYVQERTIF` |
| `use_case_2_5utr_generation.py` | Generate 5' UTRs of specified length | `python use_case_2_5utr_generation.py --utr_length medium` |
| `use_case_3_3utr_generation.py` | Generate 3' UTRs of specified length | `python use_case_3_3utr_generation.py --utr_length long` |
| `use_case_4_5utr_prediction.py` | Predict 5' UTR properties and performance | `python use_case_4_5utr_prediction.py --sequence TACGTTTTGACCTTCGTTCATTTTG` |
| `use_case_5_3utr_prediction.py` | Predict 3' UTR properties and performance | `python use_case_5_3utr_prediction.py --sequence TGTCCCCGGGTCTTCCAACGGACTGGCGTTGCCCCGG` |

## Data Directory

### Input Files
- `sample_protein_sequences.txt` - Sample protein sequences for CDS generation
- `sample_5utr_sequences.txt` - Sample 5' UTR sequences for prediction
- `sample_3utr_sequences.txt` - Sample 3' UTR sequences for prediction

### Verified Model Files
The verified runtime expects models under
`/data1024/macromnex/evidence/gemorna_mcp/artifacts/models/`:
- `gemorna_cds.pt` - Pre-trained model for CDS generation
- `gemorna_5utr.pt` - Pre-trained model for 5' UTR generation
- `gemorna_3utr.pt` - Pre-trained model for 3' UTR generation
- `5utr.pt` - Pre-trained model for 5' UTR prediction
- `3utr.pt` - Pre-trained model for 3' UTR prediction
- `cds_vocab.pkl` - CDS vocabulary for tokenization
- `prot_vocab.pkl` - Protein vocabulary for tokenization

## Running Examples

Before running examples, activate the verified runtime:

```bash
# Activate the isolated runtime
source /data1024/macromnex/runtime/gemorna_mcp/venv/bin/activate

# Run examples
python examples/use_case_1_cds_generation.py --protein_seq MVSKGEELFTGVVPILVELDGDVNGHKFSVSGEGEGDATYGKLTLKFICTTGKLPVPWPTLVTTLTYGVQCFSRYPDHMKQHDFFKSAMPEGYVQERTIF

python examples/use_case_2_5utr_generation.py --utr_length short

python examples/use_case_3_3utr_generation.py --utr_length long

python examples/use_case_4_5utr_prediction.py --input_file examples/data/sample_5utr_sequences.txt

python examples/use_case_5_3utr_prediction.py --input_file examples/data/sample_3utr_sequences.txt
```

## Batch Processing

All scripts support batch processing:

```bash
# Process multiple protein sequences
python examples/use_case_1_cds_generation.py --input_file examples/data/sample_protein_sequences.txt

# Process multiple UTR sequences
python examples/use_case_4_5utr_prediction.py --input_file examples/data/sample_5utr_sequences.txt
python examples/use_case_5_3utr_prediction.py --input_file examples/data/sample_3utr_sequences.txt
```

## Output Files

Scripts can save results to files using the `--output_file` parameter:

```bash
python examples/use_case_1_cds_generation.py --protein_seq MVSKGEELFTGVVPILVELDGDVNGHKFSVSGEGEGDATYGKLTLKFICTTGKLPVPWPTLVTTLTYGVQCFSRYPDHMKQHDFFKSAMPEGYVQERTIF --output_file cds_result.fasta

python examples/use_case_4_5utr_prediction.py --sequence TACGTTTTGACCTTCGTTCATTTTG --output_file 5utr_analysis.txt
```
