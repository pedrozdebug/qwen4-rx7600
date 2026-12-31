#!/bin/sh
# Liga a API do Qwen4 em http://127.0.0.1:8081/v1 (Ctrl+C desliga). Opcoes extras do llama-server vao no fim.
# -ncmoe 30: 30 das 40 camadas deixam os experts na RAM. Se faltar VRAM (jogo aberto), use: ./ligar.sh -ncmoe 34
# --cpu-mask 0x555: uma thread em cada nucleo de desempenho do i5-13400F.
# --cache-ram e --ctx-checkpoints: os padroes guardam ate 8 GB de conversas antigas na RAM.
cd "$(dirname "$0")" || exit 1
L=/usr/lib/ollama # o llama-server com Vulkan vem do pacote ollama-vulkan
export LD_LIBRARY_PATH=$L GGML_BACKEND_PATH=$L/vulkan/libggml-vulkan.so
exec $L/llama-server -m modelos/modelo-Q3_K.gguf --ple modelos/ngram.gguf -a qwen4-35b-a3b \
  --host 127.0.0.1 --port 8081 --cors-origins localhost -np 1 -c 32768 -b 2048 -ub 1024 \
  -ngl 99 -ncmoe 30 -fit off -t 6 --cpu-mask 0x555 --cpu-strict 1 \
  --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU \
  --cache-ram 1024 --ctx-checkpoints 8 --spec-type draft-mtp --spec-draft-n-max 2 "$@"
