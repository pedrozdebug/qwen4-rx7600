#!/usr/bin/env python3
"""Chat no terminal com o Qwen4 em 127.0.0.1:8081. Antes, ligue com ./ligar.sh"""
import json
import os
import urllib.error
import urllib.request

URL = os.environ.get("QWEN_URL", "http://127.0.0.1:8081") + "/v1/chat/completions"


def gerar(msgs, esforco):
    """Produz ("pensa"|"texto", pedaco) e por fim ("fim", timings)."""
    corpo = {"messages": msgs, "stream": True, "reasoning_effort": esforco}
    if esforco == "off":
        corpo["chat_template_kwargs"] = {"enable_thinking": False}
    req = urllib.request.Request(URL, json.dumps(corpo).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        tempos = {}
        for linha in r:
            if not linha.startswith(b"data: ") or linha.strip() == b"data: [DONE]":
                continue
            d = json.loads(linha[6:])
            if "error" in d:
                raise RuntimeError(d["error"].get("message", d["error"]))
            tempos = d.get("timings") or tempos
            for c in d.get("choices", []):
                if c["delta"].get("reasoning_content"):
                    yield "pensa", c["delta"]["reasoning_content"]
                if c["delta"].get("content"):
                    yield "texto", c["delta"]["content"]
        yield "fim", tempos


def main():
    msgs, esforco = [], "off"
    print("Comandos: /pensar liga ou desliga o raciocinio, /limpar recomeca, /sair")
    while True:
        try:
            linha = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            return print()
        if not linha:
            continue
        if linha == "/sair":
            return
        if linha == "/limpar":
            msgs = []
            continue
        if linha == "/pensar":
            esforco = "high" if esforco == "off" else "off"
            print("raciocinio", "desligado" if esforco == "off" else "ligado")
            continue
        msgs.append({"role": "user", "content": linha})
        texto, pensou = "", False
        try:
            for tipo, p in gerar(msgs, esforco):
                if tipo == "fim":
                    print(f"\n\033[2m{p.get('predicted_per_second', 0):.1f} tok/s\033[0m")
                elif tipo == "pensa":
                    pensou = True
                    print(f"\033[2m{p}\033[0m", end="", flush=True)
                else:
                    if pensou and not texto:
                        print("\n")
                    texto += p
                    print(p, end="", flush=True)
        except KeyboardInterrupt:
            print("\n(interrompido)")
        except urllib.error.HTTPError as e:
            print(f"Erro {e.code}: {e.read().decode(errors='replace')[:300]}")
        except (OSError, RuntimeError) as e:
            print(f"Erro: {e}. O servidor esta ligado? (./ligar.sh)")
        if texto:
            msgs.append({"role": "assistant", "content": texto})
        else:
            msgs.pop()  # sem resposta, a pergunta nao entra no historico


if __name__ == "__main__":
    main()
