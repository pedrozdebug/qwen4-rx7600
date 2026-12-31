#!/usr/bin/env python3
"""Liga o servidor com as opcoes dadas, valida respostas, mede e desliga.

medir.py NOME [opcoes do llama-server...]    acrescenta uma linha em medidas.jsonl
"""
import json
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8081"
HW = {(h / "name").read_text().strip(): h for h in Path("/sys/class/hwmon").iterdir()}
GPU = HW["amdgpu"] / "device"
RAM_MIN, CPU_MAX, GPU_MAX = 500, 95, 105  # MB livres e graus C: alem disso o teste e abortado
PERGUNTAS = [("Quanto e 17 vezes 23? Responda so o numero.", "391"), ("Qual a capital da Australia? Responda so o nome.", "camberra"),
             ("Escreva a palavra 'casa' ao contrario. Responda so a palavra.", "asac"), ("Em que ano o homem pisou na Lua pela primeira vez? So o ano.", "1969")]
CODIGO = "Escreva em Python uma classe Trie com insert, search, starts_with e delete, com docstrings curtas."
TEXTO = "Explique em portugues, em tres paragrafos, como funciona um motor a combustao de quatro tempos."


def mem():
    m = {k: int(v.split()[0]) // 1024 for k, v in (x.split(":") for x in Path("/proc/meminfo").read_text().splitlines())}
    return m["MemAvailable"], m["SwapTotal"] - m["SwapFree"]


def graus(chip, rotulos):
    return max(int((HW[chip] / f"{r}_input").read_text()) / 1000 for r in rotulos)


def pede(rota, corpo, limite=600):
    r = urllib.request.Request(URL + rota, json.dumps(corpo).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=limite))


def chat(texto, n):
    r = pede("/v1/chat/completions", {"messages": [{"role": "user", "content": texto}], "max_tokens": n, "temperature": 0,
                                      "reasoning_effort": "off", "chat_template_kwargs": {"enable_thinking": False}, "cache_prompt": False})
    return r["choices"][0]["message"]["content"], r["timings"]


def main():
    nome, opcoes = sys.argv[1], sys.argv[2:]
    livre0, swap0 = mem()
    (ROOT / "logs").mkdir(exist_ok=True)
    log = open(ROOT / "logs" / f"log-{nome}.txt", "w")
    p = subprocess.Popen([ROOT / "ligar.sh", *opcoes], stdout=log, stderr=log)
    pico = {"vram_mb": 0, "ram_livre_min_mb": livre0, "swap_extra_mb": 0, "cpu_c": 0, "gpu_c": 0, "aborto": None}

    def vigia():
        while p.poll() is None:
            livre, swap = mem()
            cpu, gpu = graus("coretemp", ["temp1"]), graus("amdgpu", ["temp1", "temp2", "temp3"])
            vram = int((GPU / "mem_info_vram_used").read_text()) >> 20
            pico.update(vram_mb=max(pico["vram_mb"], vram), ram_livre_min_mb=min(pico["ram_livre_min_mb"], livre), swap_extra_mb=max(pico["swap_extra_mb"], swap - swap0),
                        cpu_c=max(pico["cpu_c"], cpu), gpu_c=max(pico["gpu_c"], gpu))
            if livre < RAM_MIN or cpu > CPU_MAX or gpu > GPU_MAX:
                pico["aborto"] = f"RAM livre {livre} MB, CPU {cpu:.0f} C, GPU {gpu:.0f} C"
                p.kill()
            time.sleep(0.2)

    threading.Thread(target=vigia, daemon=True).start()
    res, t = {"nome": nome, "opcoes": opcoes}, time.time()
    try:
        while True:
            if p.poll() is not None:
                raise RuntimeError("o servidor nao subiu")
            try:
                urllib.request.urlopen(URL + "/health", timeout=2)
                break
            except OSError:
                time.sleep(0.5)
        res["carga_s"] = round(time.time() - t, 1)
        respostas = [chat(q, 16)[0].strip() for q, _ in PERGUNTAS]
        res["certas"] = f"{sum(c in r.lower() for r, (_, c) in zip(respostas, PERGUNTAS))}/{len(PERGUNTAS)}"
        res["respostas"] = respostas
        chat("Escreva um conto curto sobre um farol.", 150)  # aquece: os experts vem do disco na primeira vez
        texto, tm = chat(TEXTO, 200)
        codigo, tc = chat(CODIGO, 200)
        res.update(tok_s=round(tm["predicted_per_second"], 1), tok_s_codigo=round(tc["predicted_per_second"], 1), texto=texto, codigo=codigo)
        longo = "\n".join(f"Item {i}: o lote {i * 37 % 1000} foi conferido na data {i % 28 + 1}." for i in range(1, 80)) + "\nQual o numero do lote do Item 50? So o numero."
        r, tm = chat(longo, 12)
        res.update(prompt_tokens=tm["prompt_n"], prompt_tok_s=round(tm["prompt_per_second"], 1), achou_no_longo=str(50 * 37 % 1000) in r)
    except (OSError, RuntimeError, KeyError) as e:
        res["erro"] = repr(e)
    finally:
        p.terminate()
        try:
            p.wait(20)
        except subprocess.TimeoutExpired:
            p.kill()
    res["pico"] = pico
    with open(ROOT / "medidas.jsonl", "a") as f:
        f.write(json.dumps(res, ensure_ascii=False) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit("erro" in res)


main()
