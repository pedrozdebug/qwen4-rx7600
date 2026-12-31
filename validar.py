#!/usr/bin/env python3
"""Compara GPU e CPU no mesmo arquivo: mesmos prefixos, probabilidade do proximo token.

validar.py coletar SAIDA.json [REF.json]   usa o servidor ligado; com REF, repete os prefixos dela
validar.py comparar GPU.json CPU.json      sai com erro se divergirem
"""
import json
import math
import sys
import urllib.request

URL = "http://127.0.0.1:8081"
LONGO = "\n".join(f"Item {i}: o lote {i * 37 % 1000} foi conferido na data {i % 28 + 1}." for i in range(1, 131))
PROMPTS = ["Explique em portugues o que e fotossintese.", "Write a Python function that merges two sorted lists.",
           "Resolva passo a passo: um trem percorre 180 km em 2h15. Qual a velocidade media?",
           LONGO + "\nQual o numero do lote do Item 77? Explique."]  # o ultimo passa de 2048 tokens: atencao esparsa
CORTES = [0, 5, 17, 40]


def pede(rota, corpo):
    r = urllib.request.Request(URL + rota, json.dumps(corpo).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=900))


def coletar(saida, ref=None):
    prefixos = json.load(open(ref))["prefixos"] if ref else []
    if not ref:
        for p in PROMPTS:
            t = pede("/apply-template", {"messages": [{"role": "user", "content": p}], "chat_template_kwargs": {"enable_thinking": False}})["prompt"]
            ids = pede("/tokenize", {"content": t, "add_special": False, "parse_special": True})["tokens"]
            g = pede("/completion", {"prompt": ids, "n_predict": 41, "temperature": 0, "return_tokens": True})["tokens"]
            prefixos += [ids + g[:c] for c in (CORTES if len(ids) < 2000 else CORTES[:1] + CORTES[-1:]) if c <= len(g)]
    res = []
    for ids in prefixos:
        r = pede("/completion", {"prompt": ids, "n_predict": 1, "n_probs": 20, "temperature": 0, "post_sampling_probs": False})
        res.append([[x["id"], x["logprob"]] for x in r["completion_probabilities"][0]["top_logprobs"]])
        print(len(ids), res[-1][0], flush=True)
    json.dump({"prefixos": prefixos, "top": res}, open(saida, "w"))


def comparar(a, b):
    a, b = json.load(open(a)), json.load(open(b))
    assert a["prefixos"] == b["prefixos"]
    ruins = 0
    for ids, x, y in zip(a["prefixos"], a["top"], b["top"]):
        dx, dy = dict(map(tuple, x)), dict(map(tuple, y))
        comuns = dx.keys() & dy.keys()
        kl = sum(math.exp(dy[k]) * (dy[k] - dx[k]) for k in comuns)  # so nos tokens do top 20 dos dois
        margem = y[0][1] - y[1][1]
        certo = abs(kl) < 0.05 and (x[0][0] == y[0][0] or margem < 0.3)  # empate pode trocar por arredondamento
        ruins += not certo
        print(f"{len(ids):5} tokens: gpu={x[0][0]} cpu={y[0][0]} KL={kl:+.1e} comuns={len(comuns)}/20 margem={margem:.2f} {'ok' if certo else 'DIVERGIU'}")
    print("TUDO OK" if not ruins else f"{ruins} DIVERGENCIAS")
    sys.exit(bool(ruins))


if __name__ == "__main__":
    {"coletar": coletar, "comparar": comparar}[sys.argv[1]](*sys.argv[2:])
