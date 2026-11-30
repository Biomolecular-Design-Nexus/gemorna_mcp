FROM condaforge/miniforge3:24.11.3-2

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# Single env (/app/env): MCP server + job scripts (the job manager runs bare
# `python`, which resolves to /app/env/bin/python via PATH).
# CPU PyTorch: the current scripts never run the network on a device (see README/known issues).
RUN mamba create -y -p /app/env python=3.10 numpy=1.26.4 pip && mamba clean -afy
RUN /app/env/bin/pip install --no-cache-dir \
      torch==2.2.0 --index-url https://download.pytorch.org/whl/cpu
RUN /app/env/bin/pip install --no-cache-dir \
      fastmcp==2.14.1 "mcp<2" loguru numpy==1.26.4 pandas==2.0.2 tqdm torchtext==0.6.0

# GEMORNA source (scripts chdir into repo/GEMORNA and add repo/GEMORNA/src to sys.path),
# pinned commit. Checkpoints are Git LFS objects: fetch them from GitHub's LFS media
# endpoint at the same commit and verify the LFS sha256 oids.
ARG GEMORNA_COMMIT=3bba88e4c0a32377dcfac8caa492709b954f9d9e
RUN for i in 1 2 3; do git clone https://github.com/RainaBio/GEMORNA /app/repo/GEMORNA && break || sleep 10; done \
    && git -C /app/repo/GEMORNA checkout ${GEMORNA_COMMIT} \
    && rm -rf /app/repo/GEMORNA/.git \
    && cd /app/repo/GEMORNA/checkpoints \
    && for f in 3utr.pt 5utr.pt gemorna_3utr.pt gemorna_5utr.pt gemorna_cds.pt; do \
         wget -q --tries=3 -O $f https://media.githubusercontent.com/media/RainaBio/GEMORNA/${GEMORNA_COMMIT}/checkpoints/$f; done \
    && printf '%s\n' \
       "4286024cf202fe875a10bf3f32fe8073db9849c5a064a666ad30bcd0258554f3  3utr.pt" \
       "efe1875904f003aedb1c626709e3b1d4e8ffe9ca70df5a456d7a2544c0577037  5utr.pt" \
       "ad4072b78696d6e9411fd3bfa540027a556c6ce404a0e1cc2aa471d3e6213c37  gemorna_3utr.pt" \
       "b4298fd127304d19a1fc55ee70be5e3171bf6808e9c761dc35f2c392a9a95af3  gemorna_5utr.pt" \
       "053de4e6c164a1b24378629229cc44d957dda776231e99698f9f42cbacb6757e  gemorna_cds.pt" \
       | sha256sum -c -

COPY --chmod=a+rX src/ ./src/
COPY --chmod=a+rX scripts/ ./scripts/
COPY --chmod=a+rX configs/ ./configs/
COPY --chmod=a+rX examples/ ./examples/

RUN mkdir -p /app/jobs /app/results /app/tmp /app/output \
    && chmod a+rwx /app/jobs /app/results /app/tmp /app/output

# scripts/lib/gemorna_adapter.py requires GEMORNA_OUTPUT_ROOT under /data1024 (not configurable)
RUN mkdir -p /data1024/macromnex/outputs && chmod a+rwx /data1024/macromnex/outputs

ENV HOME=/tmp \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib \
    NUMBA_CACHE_DIR=/tmp/numba_cache \
    TORCHINDUCTOR_CACHE_DIR=/tmp/torch_cache \
    GEMORNA_DATA_ROOT=/app/jobs \
    GEMORNA_UPSTREAM_DIR=/app/repo/GEMORNA \
    GEMORNA_MODEL_DIR=/app/repo/GEMORNA/checkpoints \
    GEMORNA_OUTPUT_ROOT=/data1024/macromnex/outputs \
    PATH=/app/env/bin:$PATH
ENTRYPOINT []
CMD ["/app/env/bin/python", "src/server.py"]
