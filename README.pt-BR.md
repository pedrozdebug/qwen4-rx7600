![qwen4-rx7600: um modelo de 35B numa Radeon de 8 GB](imagens/banner.png)

[English](README.md)

Scripts e medições para rodar o **Qwen4-35B-A3B** num PC comum: uma Radeon RX 7600 de 8 GB, 16 GB de RAM e Linux. Sem ROCm e sem compilar nada: usa o `llama-server` com Vulkan que vem no pacote `ollama-vulkan`.

## Resultados

Medido num i5-13400F, 16 GB de RAM, RX 7600 de 8 GB e CachyOS (Mesa 26.3.3, llama.cpp 1.2.0).

| | |
|---|---|
| Texto / código, temperatura 0 | **38 / 47 a 50 tokens/s** |
| 6 minutos seguidos, com raciocínio | 33 a 50 tokens/s |
| Leitura de um prompt de 1656 tokens | ~300 tokens/s |
| VRAM em uso, com a área de trabalho | 8,0 de 8,2 GB |
| RAM | 0,9 GB, mais ~9,6 GB do modelo em cache de arquivo |
| Pico de temperatura | CPU 59 °C, GPU 70 °C |
| Contexto | 32.768 tokens |

Repetições da mesma configuração variam uns 15%.

## Como funciona

![O modelo é dividido entre GPU, RAM e SSD](imagens/projeto.png)

O modelo não cabe em 8 GB de VRAM, então fica dividido em três:

- **GPU:** a atenção, a camada de saída e os experts de 10 das 40 camadas.
- **RAM:** os experts das outras 30 camadas, calculados pela CPU.
- **SSD:** a tabela de n-gramas, de 11,5 GB. Só são lidas as linhas de que cada token precisa.

A geração especulativa, com a camada MTP do próprio modelo, faz o resto: de 25 para 38 tokens/s.

## Como usar

Você precisa de uma placa com Vulkan e 8 GB, 16 GB de RAM, Python 3, `curl` e o pacote `ollama-vulkan` (Arch e derivados). O Ollama precisa estar instalado, mas não ligado. Em outras distros, troque o `L=` do `ligar.sh` pela pasta do seu `llama-server`, versão 1.2.0 ou mais nova.

```bash
./baixar.sh   # baixa 28,1 GB, confere os SHA-256 e prepara a tabela de n-gramas
./ligar.sh    # liga a API em http://127.0.0.1:8081/v1
./chat.py     # chat no terminal, em outro terminal
```

Espaço em disco: 28,1 GB em btrfs ou XFS com reflink, 39,7 GB em ext4, porque a tabela de n-gramas é copiada para corrigir o cabeçalho.

A API é compatível com OpenAI, com streaming, raciocínio (`reasoning_effort`) e tools. O nome do modelo é `qwen4-35b-a3b`. Não é um modelo do Ollama: ele não aparece no `ollama list`.

Se faltar VRAM, por exemplo com um jogo aberto, passe mais camadas para a RAM: `./ligar.sh -ncmoe 34` (mais lento, não medido).

## As respostas estão certas?

- O `validar.py` compara GPU e CPU no mesmo arquivo: mesmo próximo token em 14 de 14 pontos, KL até 0,011, inclusive em prompts com mais de 2.700 tokens.
- Existe um [relato aberto](https://github.com/ggml-org/llama.cpp/issues/34525) de texto corrompido com Qwen4 em Radeon com Vulkan. Ele não apareceu aqui em 24 respostas longas. Um usuário desse relato diz que a tabela de n-gramas Q8_0 ainda causa o problema, por isso este projeto usa a IQ4_NL.

## O que não ajudou

| Teste | Texto, tokens/s |
|---|---|
| Sem geração especulativa | 25 |
| MTP com 1 ou 3 tokens em vez de 2 | 33 / 31 |
| `--moe-cache-mib` | 27: nem todos os experts cabem em 16 GB de RAM |
| `--moe-cache-fit` | 8 |
| `--load-mode none` | falha: falta memória para a GPU |
| 16 threads em vez de 6 presas aos núcleos de desempenho | 20 |

Os números brutos estão em `medidas.jsonl`. O `medidas-frias.jsonl` guarda a primeira rodada, sem aquecimento. Para medir a sua configuração, rode `./medir.py NOME [opções do llama-server]`. Ele precisa de CPU Intel e GPU AMD por causa dos sensores de temperatura, e para se algo esquentar demais ou a RAM acabar.

## Limitações

- Testado num único PC.
- Imagens e conversas perto do limite de 32 mil tokens não foram testadas.
- Uma atualização do Ollama pode mudar o `llama-server` que vem com ele.

## Créditos

- [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B), da Qwen (Apache 2.0)
- [Quantização GSQ-RCO Q3_K](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF), da ISTA-DASLab
- [Tabela de n-gramas IQ4_NL](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF), da Unsloth
- [llama.cpp](https://github.com/ggml-org/llama.cpp) e [Ollama](https://github.com/ollama/ollama)

Scripts, medições e texto feitos com o [Claude Code](https://claude.com/claude-code). Imagens feitas com o OpenDesign. Sem ligação com a Qwen ou a AMD.

Licença [MIT](LICENSE) para os scripts. Os modelos mantêm as licenças deles.
