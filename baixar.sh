#!/bin/sh
# Baixa ou retoma o modelo e a tabela de n-gramas (28,1 GB) e confere os SHA-256.
cd "$(dirname "$0")" && mkdir -p modelos && cd modelos || exit 1
HF=https://huggingface.co
pega() { # arquivo sha256 tamanho url
  [ "$(stat -c %s "$1" 2>/dev/null)" = "$3" ] || curl -fsSL -C - --retry 20 --retry-delay 5 --retry-all-errors -o "$1" "$4" || return 1
  echo "$2  $1" | sha256sum -c
}
pega modelo-Q3_K.gguf 9dfb9b4696d471f16497e8053fd209550858f3dd64ebee7e2572a6e76cfc54f5 16614736160 \
  $HF/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/resolve/5b8788d17dd22efd7ba0b78c05ac2d02ce35a121/Qwen4-35B-A3B-GSQ-RCO-Q3_K-00001-of-00002.gguf & a=$!
pega ngram-IQ4_NL.gguf da740466adc6ca45106b7bb1612a6f47be3c0079364be382c299aa001287ba2b 11520258240 \
  $HF/unsloth/Qwen4-35B-A3B-GGUF/resolve/e1bd2361e113c6445bcacb4f1f9c8b99e46a2dda/engram/Qwen4-35B-A3B-engram-IQ4_NL.gguf_file & b=$!
wait $a; ra=$?; wait $b; rb=$?
[ $ra = 0 ] && [ $rb = 0 ] && echo INTEGRO || { echo "FALHOU: rode de novo para retomar" >&2; exit 1; }

# A tabela avulsa da Unsloth diz ser a parte 0 de 1; o modelo espera a parte 1 de 2, com 912 tensores ao todo.
# A correcao vai numa copia (no btrfs ela divide o espaco com o original). Offsets do cabecalho deste arquivo exato.
cp --reflink=auto ngram-IQ4_NL.gguf ngram.gguf &&
  printf '\001\000' | dd of=ngram.gguf bs=1 seek=44 conv=notrunc status=none &&
  printf '\002\000' | dd of=ngram.gguf bs=1 seek=69 conv=notrunc status=none &&
  printf '\220\003\000\000' | dd of=ngram.gguf bs=1 seek=102 conv=notrunc status=none && echo "tabela pronta"
