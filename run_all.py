"""
run_all.py — Levanta los 5 servidores API de dportenis.mx en paralelo.

Uso:
    python run_all.py                  # Levanta los 5 APIs (mock mode)
    python run_all.py --live           # Levanta el comparador en modo real (requiere TAVILY_API_KEY)
    python run_all.py --only deal      # Levanta solo el Deal Hunter API
    python run_all.py --only comparador --live

Puertos asignados:
    8001 — Deal Hunter API
    8002 — Review Analyst API
    8003 — Personal Shopper API
    8004 — Customer Service API
    8005 — Comparador de Precios API

Prerequisitos:
    pip install -r requirements.txt
"""

import subprocess
import sys
import os
import time
import signal
import argparse
from pathlib import Path

BASE_DIR = Path(__file__).parent

SERVICES = {
    "deal":       {"script": "deal_hunter_api.py",      "port": 8001, "name": "Deal Hunter"},
    "review":     {"script": "review_analyst_api.py",   "port": 8002, "name": "Review Analyst"},
    "shopper":    {"script": "personal_shopper_api.py", "port": 8003, "name": "Personal Shopper"},
    "service":    {"script": "service_agent_api.py",    "port": 8004, "name": "Customer Service"},
    "comparador": {"script": "comparador_precios_api.py","port": 8005, "name": "Comparador de Precios"},
}

processes = []


def start_service(key: str, service: dict, live: bool = False) -> subprocess.Popen:
    script_path = BASE_DIR / service["script"]
    cmd = [sys.executable, str(script_path)]
    if key == "comparador" and not live:
        cmd.append("--mock")
    env = os.environ.copy()
    print(f"  🚀  {service['name']} (:{service['port']})  ←  {service['script']}")
    proc = subprocess.Popen(cmd, env=env)
    return proc


def shutdown(sig, frame):
    print("\n\n🛑  Deteniendo todos los servidores...")
    for p in processes:
        p.terminate()
    for p in processes:
        try:
            p.wait(timeout=3)
        except subprocess.TimeoutExpired:
            p.kill()
    print("✅  Todos los servidores detenidos.")
    sys.exit(0)


def main():
    parser = argparse.ArgumentParser(description="Levanta las APIs de dportenis.mx")
    parser.add_argument("--live", action="store_true", help="Usar Tavily real en el Comparador (requiere TAVILY_API_KEY)")
    parser.add_argument("--only", type=str, default=None, help="Levantar solo un servicio (deal|review|shopper|service|comparador)")
    args = parser.parse_args()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    if args.live and not os.environ.get("TAVILY_API_KEY"):
        print("⚠️  --live requiere la variable de entorno TAVILY_API_KEY.")
        print("   Exporta la key: export TAVILY_API_KEY='tvly-xxxx'")
        sys.exit(1)

    to_start = {}
    if args.only:
        if args.only not in SERVICES:
            print(f"❌  Servicio desconocido: '{args.only}'. Opciones: {', '.join(SERVICES)}")
            sys.exit(1)
        to_start = {args.only: SERVICES[args.only]}
    else:
        to_start = SERVICES

    print("\n" + "═" * 60)
    print("  🏃  dportenis.mx — API Mock Stack")
    print("═" * 60)
    print(f"  Modo: {'LIVE (Tavily real)' if args.live else 'MOCK (datos locales)'}\n")

    for key, service in to_start.items():
        proc = start_service(key, service, live=args.live)
        processes.append(proc)

    # Give servers time to initialize
    time.sleep(1.5)

    print("\n" + "─" * 60)
    print("  ✅  Servidores activos:\n")
    for key, service in to_start.items():
        print(f"      http://localhost:{service['port']}  ({service['name']})")
    print("\n  Endpoints base:")
    for key, service in to_start.items():
        print(f"      GET  http://localhost:{service['port']}/health")
    print("\n  CTRL+C para detener todos los servidores.")
    print("─" * 60 + "\n")

    # Keep alive and check for crashes
    while True:
        time.sleep(5)
        for i, proc in enumerate(processes):
            if proc.poll() is not None:
                service_keys = list(to_start.keys())
                crashed_key = service_keys[i] if i < len(service_keys) else "?"
                crashed_svc = to_start.get(crashed_key, {})
                print(f"\n⚠️  {crashed_svc.get('name', crashed_key)} se detuvo (código {proc.returncode}). Reiniciando...")
                new_proc = start_service(crashed_key, crashed_svc, live=args.live)
                processes[i] = new_proc


if __name__ == "__main__":
    main()
