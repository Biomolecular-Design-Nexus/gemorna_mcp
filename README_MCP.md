# GEMORNA MCP Server

MCP server providing GEMORNA tools for mRNA sequence generation and property prediction.

## Installation

```bash
# Activate the isolated runtime
source /data1024/macromnex/runtime/gemorna_mcp/venv/bin/activate

# Install dependencies
pip install fastmcp loguru
```

## Usage

### With Claude Desktop
Add to Claude config (`~/.claude/mcp_servers.json`):
```json
{
  "mcpServers": {
    "GEMORNA": {
      "command": "mamba",
      "args": ["run", "-p", "./env", "python", "src/server.py"]
    }
  }
}
```

### With fastmcp CLI
```bash
fastmcp install claude-code src/server.py
```

### Development Mode
```bash
# Start in development mode
fastmcp dev src/server.py

# Test with MCP inspector
npx @anthropic/mcp-inspector src/server.py
```

## Available Tools

### Quick Operations (Sync API)
These tools return results immediately (1-3 seconds):

| Tool | Description | Runtime |
|------|-------------|---------|
| `generate_cds_sequence` | Generate coding sequences from protein sequences | ~2.5s |
| `generate_utr5_sequence` | Generate 5' UTR sequences with length control | ~1.8s |
| `generate_utr3_sequence` | Generate 3' UTR sequences with regulatory elements | ~1.9s |
| `predict_utr5_properties` | Predict translation efficiency and ribosome binding | ~1.5s |
| `predict_utr3_properties` | Predict mRNA stability and regulatory elements | ~1.6s |
| `validate_sequence_format` | Validate biological sequence format and content | ~0.1s |
| `get_gemorna_info` | Get tool information and capabilities | ~0.1s |

### Long-Running Tasks (Submit API)
These tools return a job_id for tracking:

| Tool | Description | Use Case |
|------|-------------|----------|
| `submit_cds_generation` | Batch CDS generation for multiple proteins | Multiple protein sequences |
| `submit_utr5_generation` | Batch 5' UTR generation | Many sequence variants |
| `submit_utr3_generation` | Batch 3' UTR generation | Many sequence variants |
| `submit_utr5_prediction` | Batch 5' UTR property prediction | Multiple UTR sequences |
| `submit_utr3_prediction` | Batch 3' UTR property prediction | Multiple UTR sequences |

### Job Management
| Tool | Description |
|------|-------------|
| `get_job_status` | Check job progress |
| `get_job_result` | Get results when completed |
| `get_job_log` | View execution logs |
| `cancel_job` | Cancel running job |
| `list_jobs` | List all jobs |

## Workflow Examples

### Quick Analysis (Sync)
```
Use the generate_cds_sequence tool with protein_seq "MVSKGEELFTG"
→ Returns: {"status": "success", "results": [...], "metadata": {...}}
```

### Long-Running Prediction (Async)
```
1. Submit: Use submit_cds_generation with protein_sequences ["MVSK", "MALD", "MGKL"]
   → Returns: {"job_id": "abc123", "status": "submitted"}

2. Check: Use get_job_status with job_id "abc123"
   → Returns: {"status": "running", "submitted_at": "...", ...}

3. Get result: Use get_job_result with job_id "abc123"
   → Returns: {"status": "success", "result": {...}}
```

### Batch Processing
```
Use submit_utr5_prediction with sequences ["TACGTTTT...", "GGGAAAC...", "CCCTTTT..."]
→ Processes all sequences in a single job
→ Use get_job_result to retrieve all results together
```

### Sequence Validation
```
Use validate_sequence_format with sequence "ATGAAACGCTAA" and sequence_type "dna"
→ Returns: {"valid": true, "detected_type": "dna", "sequence_length": 12}
```

## Input/Output Formats

### Inputs
- **Protein sequences**: Standard single-letter amino acid codes (e.g., "MVSKGEEL")
- **RNA sequences**: Nucleotides A, U, C, G (e.g., "AUCGAUCG")
- **Length categories**: "short", "medium", "long"
- **Files**: FASTA format or plain text (one sequence per line)

### Outputs
- **Generated sequences**: FASTA format with metadata
- **Predictions**: JSON with scores, confidence, and analysis
- **Properties**: Translation efficiency, stability, regulatory elements
- **Job results**: Complete results with execution metadata

## Device Support

All tools support automatic device detection:
- **"auto"**: Automatically use GPU if available, fallback to CPU
- **"cuda"**: Force GPU usage (requires CUDA-compatible GPU)
- **"cpu"**: Force CPU usage (always works)

## Error Handling

All tools return structured error responses:
```json
{
  "status": "error",
  "error": "Description of the error",
  "error_type": "ValueError"
}
```

Common scenarios:
- Invalid sequences: Clear validation messages
- Missing models: Explicit `model unavailable` error unless mock is requested
- Device unavailable: Error; device selection must be valid
- File not found: Helpful error messages with suggestions

## Performance

### Throughput
- **Single sequences**: 1-3 seconds per operation
- **Batch processing**: ~20-40 sequences/minute
- **Memory usage**: ~50MB base + 10MB per sequence

### Scaling
- **Concurrent jobs**: Resource-bound; no durable unbounded job queue
- **Large batches**: Linear scaling with sequence count
- **GPU acceleration**: Requires the exclusive scheduler and a CUDA-capable device

## Development

### Running Tests
```bash
# Test server functionality
PYTHONPATH=src /data1024/macromnex/runtime/gemorna_mcp/venv/bin/python src/test_server.py

# Test individual components
PYTHONPATH=src /data1024/macromnex/runtime/gemorna_mcp/venv/bin/python -c "from server import mcp; print('Server ready')"
PYTHONPATH=src /data1024/macromnex/runtime/gemorna_mcp/venv/bin/python -c "from jobs.manager import job_manager; print('Job manager ready')"
```

### Project Structure
```
src/
├── server.py              # Main MCP server
├── jobs/
│   ├── manager.py         # Job queue management
│   └── store.py           # Job status definitions
└── utils.py               # Validation and utilities

scripts/                   # Clean GEMORNA scripts
├── cds_generation.py      # CDS generation
├── utr5_generation.py     # 5' UTR generation
├── utr5_prediction.py     # 5' UTR prediction
├── utr3_generation.py     # 3' UTR generation
├── utr3_prediction.py     # 3' UTR prediction
└── lib/                   # Shared utilities
    ├── io.py              # File I/O functions
    └── utils.py           # Sequence processing

configs/                   # Configuration files
├── master_config.json     # Master configuration
└── *_config.json          # Tool-specific configs
```

### Adding Custom Tools

1. Create script in `scripts/` directory
2. Add tool function to `src/server.py`
3. Update configuration in `configs/`
4. Test with `test_server.py`

## Troubleshooting

### Server Won't Start
```bash
# Check dependencies
pip list | grep fastmcp

# Check environment
python -c "import torch; print('✅ PyTorch works')"

# Check imports
python -c "from src.server import mcp; print('✅ Server imports')"
```

### Jobs Not Running
```bash
# Check job status
python -c "from src.jobs.manager import job_manager; print(job_manager.list_jobs())"

# Check logs directory
ls -la /data1024/macromnex/evidence/gemorna_mcp/jobs/*/job.log
```

### Performance Issues
- **GPU not detected**: Check CUDA installation and device parameter
- **Slow inference**: Verify model files are present and device is correct
- **Memory issues**: Reduce batch sizes or use CPU device

## Support

- **Documentation**: See `src/reports/step6_mcp_tools.md` for detailed tool documentation
- **Examples**: All tools include usage examples in docstrings
- **Testing**: Use provided test scripts to verify functionality
- **Configuration**: Modify `configs/master_config.json` for customization

## License

This MCP server is provided as-is for educational and research purposes. The underlying GEMORNA model has its own licensing terms.
