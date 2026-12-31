![qwen4-rx7600: a 35B model on an 8 GB Radeon](imagens/banner-en.png)

[Português](README.pt-BR.md)

Scripts and measurements for running **Qwen4-35B-A3B** on an ordinary PC: an 8 GB Radeon RX 7600, 16 GB of RAM and Linux. No ROCm and no custom build: it uses the Vulkan `llama-server` that ships with the `ollama-vulkan` package.

## Results

Measured on an i5-13400F, 16 GB of RAM, an RX 7600 8 GB and CachyOS (Mesa 26.3.3, llama.cpp 1.2.0).

| | |
|---|---|
| Text / code, temperature 0 | **38 / 47 to 50 tokens/s** |
| 6 minutes non-stop, reasoning on | 33 to 50 tokens/s |
| Reading a 1656-token prompt | ~300 tokens/s |
| VRAM in use, desktop included | 8.0 of 8.2 GB |
| RAM | 0.9 GB, plus ~9.6 GB of model weights in the file cache |
| Peak temperature | CPU 59 °C, GPU 70 °C |
| Context | 32,768 tokens |

Runs of the same setup vary by about 15%.

## How it works

![The model is split across GPU, RAM and SSD](imagens/project-en.png)

The model does not fit in 8 GB of VRAM, so it is split in three:

- **GPU:** attention, the output layer and the experts of 10 of the 40 layers.
- **RAM:** the experts of the other 30 layers, computed by the CPU.
- **SSD:** the 11.5 GB n-gram table. Only the rows each token needs are read.

Speculative decoding with the model's own MTP layer does the rest: 25 to 38 tokens/s.

## Usage

You need a Vulkan GPU with 8 GB, 16 GB of RAM, Python 3, `curl`, and the `ollama-vulkan` package (Arch and derivatives). Ollama must be installed, but does not have to be running. On other distros, change `L=` in `ligar.sh` to the folder that holds your `llama-server`, version 1.2.0 or later.

```bash
./baixar.sh   # downloads 28.1 GB, checks the SHA-256 and prepares the n-gram table
./ligar.sh    # starts the API at http://127.0.0.1:8081/v1
./chat.py     # terminal chat, in another terminal
```

Disk space: 28.1 GB on btrfs or XFS with reflink, 39.7 GB on ext4, because the n-gram table is copied to fix its header.

The API is OpenAI-compatible, with streaming, reasoning (`reasoning_effort`) and tool calls. The model name is `qwen4-35b-a3b`. This is not an Ollama model: it does not show up in `ollama list`.

If VRAM runs out, for example with a game open, move more layers to RAM: `./ligar.sh -ncmoe 34` (slower, not measured).

The chat interface and code comments are in Portuguese.

## Is the output correct?

- `validar.py` compares GPU and CPU on the same file: same next token at 14 of 14 points, KL up to 0.011, including prompts of over 2,700 tokens.
- There is an [open report](https://github.com/ggml-org/llama.cpp/issues/34525) of corrupted Qwen4 output on Radeon cards with Vulkan. It did not show up here in 24 long answers. A user in that report says the Q8_0 n-gram table still triggers it, so this project uses IQ4_NL.

## What did not help

| Tried | Text, tokens/s |
|---|---|
| No speculative decoding | 25 |
| MTP with 1 or 3 draft tokens instead of 2 | 33 / 31 |
| `--moe-cache-mib` | 27: the experts do not all fit in 16 GB of RAM |
| `--moe-cache-fit` | 8 |
| `--load-mode none` | fails: not enough memory for the GPU |
| 16 threads instead of 6 pinned to performance cores | 20 |

Raw numbers are in `medidas.jsonl`. `medidas-frias.jsonl` holds the first round, without a warm-up. To measure your own setup, run `./medir.py NAME [llama-server options]`. It needs an Intel CPU and an AMD GPU for the temperature sensors, and stops if either gets too hot or RAM runs low.

## Limitations

- Tested on a single PC.
- Images and conversations close to the 32k limit were not tested.
- An Ollama update can change the bundled `llama-server`.

## Credits

- [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B), by Qwen (Apache 2.0)
- [GSQ-RCO Q3_K quantization](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF), by ISTA-DASLab
- [IQ4_NL n-gram table](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), by Unsloth
- [llama.cpp](https://github.com/ggml-org/llama.cpp) and [Ollama](https://github.com/ollama/ollama)

Scripts, measurements and text made with [Claude Code](https://claude.com/claude-code). Images made with OpenDesign. Not affiliated with Qwen or AMD.

[MIT](LICENSE) license for the scripts. The models keep their own licenses.
