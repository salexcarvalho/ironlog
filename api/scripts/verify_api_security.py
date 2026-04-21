import httpx
import asyncio
import sys

BASE_URL = "http://localhost:9501"
API_PREFIX = "/api/v1"

TEST_CASES = [
    # (Path, Expected Status, Description)
    ("/", 200, "Root API Info (Public)"),
    (f"{API_PREFIX}/health", 200, "Health Check (Public)"),
    (f"{API_PREFIX}/auth/login", 405, "Auth Login (Public - 405 because it is POST)"),
    (f"{API_PREFIX}/exercises/", 401, "Exercises Library (Should be Protected)"),
    (f"{API_PREFIX}/exercises/muscle-groups", 401, "Muscle Groups (Should be Protected)"),
    (f"{API_PREFIX}/sync/pull", 401, "Sync API (Should be Protected)"),
    (f"{API_PREFIX}/whitelabel/config/default", 200, "Whitelabel Config (Public - Guest Theme)"),
]

async def run_security_check():
    print(f"--- Iniciando Auditoria de Endpoints Públicos ({BASE_URL}) ---")
    
    async with httpx.AsyncClient() as client:
        failures = 0
        for path, expected_status, desc in TEST_CASES:
            try:
                # Use GET for checks, change for specific endpoints if needed
                method = "POST" if "login" in path else "GET"
                response = await client.request(method, f"{BASE_URL}{path}")
                
                status = response.status_code
                icon = "✅" if status == expected_status else "❌"
                
                print(f"{icon} {desc}: {path}")
                print(f"   Status: {status} (Esperado: {expected_status})")
                
                if status != expected_status:
                    failures += 1
            except Exception as e:
                print(f"❌ Erro ao acessar {path}: {e}")
                failures += 1
                
    print("\n--- Auditoria Finalizada ---")
    if failures > 0:
        print(f"ALERTA: {failures} falhas detectadas na política de segurança.")
        sys.exit(1)
    else:
        print("Sucesso: Todos os endpoints estão seguindo a política de segurança definida.")

if __name__ == "__main__":
    asyncio.run(run_security_check())
