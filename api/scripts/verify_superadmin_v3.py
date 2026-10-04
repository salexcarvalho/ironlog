import asyncio
import httpx
import sys
import os

API_URL = "http://localhost:9501/api/v1"

class IronLogQA:
    def __init__(self):
        self.admin_email = os.environ.get("SEED_DASHBOARD_ADMIN_EMAIL", "admin@ironlog.local")
        self.admin_pass = "password123"
        self.control_email = "admin@test.com"
        self.control_pass = "Admin1234!"
        self.token_admin = None
        self.token_control = None
        self.gym_id = None

    async def login(self, email, password):
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{API_URL}/auth/login",
                json={"email": email, "password": password}
            )
            json_resp = resp.json()
            if resp.status_code == 200 and "data" in json_resp and "tokens" in json_resp["data"]:
                return json_resp["data"]["tokens"]["access_token"]
            print(f"DEBUG: Login result for {email} ({resp.status_code}): {json_resp}")
            return None

    async def run_test(self):
        print("🟡 Iniciando Verificações de QA...")

        # 1. Login Admin
        self.token_admin = await self.login(self.admin_email, self.admin_pass)
        if not self.token_admin:
            print(f"❌ Erro ao logar como Admin ({self.admin_email})")
            return

        print("✅ Admin logado com sucesso.")

        # 2. Login User
        self.token_control = await self.login(self.control_email, self.control_pass)
        if not self.token_control:
            print(f"❌ Erro ao logar como Usuário de Controle ({self.control_email})")
            # Continuamos o teste mesmo sem o user login se possível
        else:
            print("✅ Usuário de controle logado com sucesso.")

            # 2. Listar Academias
            async with httpx.AsyncClient() as client:
                print("Verificando acesso a academias...")
                resp = await client.get(
                    f"{API_URL}/management/gyms",
                    headers={"Authorization": f"Bearer {self.token_admin}"}
                )
                if resp.status_code == 200:
                    gyms = resp.json()["data"]["gyms"]
                    print(f"✅ SuperAdmin listou {len(gyms)} academias.")
                    if gyms:
                        self.gym_id = gyms[0]["id"]
                        print(f"📍 Usando academia: {gyms[0]['name']} ({self.gym_id})")
                else:
                    print(f"❌ Erro ao listar academias: {resp.text}")

                if not self.gym_id:
                    print("❌ Não foi possível obter um Gym ID para continuar.")
                    return

                # 3. Listar Exercícios Globais
                print("Verificando exercícios globais...")
                resp = await client.get(
                    f"{API_URL}/management/exercises",
                    headers={
                        "Authorization": f"Bearer {self.token_admin}",
                        "X-Gym-Id": self.gym_id
                    }
                )
                if resp.status_code == 200:
                    exercises = resp.json()["data"]["items"]
                    print(f"✅ SuperAdmin listou {len(exercises)} exercícios.")
                else:
                    print(f"❌ Erro ao listar exercícios: {resp.text}")

        # 4. Teste SuperAdmin Bypass (Management Endpoint)
        if self.gym_id and self.token_admin:
            print("🚀 Testando bypass de SuperAdmin no endpoint de gerenciamento...")
            async with httpx.AsyncClient() as client:
                headers = {"Authorization": f"Bearer {self.token_admin}", "X-Gym-Id": self.gym_id}
                resp = await client.get(f"{API_URL}/management/workout-templates", headers=headers)
                
                if resp.status_code == 200:
                    print("🔥 SUCESSO: SuperAdmin acessou templates de gerenciamento!")
                    templates = resp.json()["data"]["items"]
                    globals = [t for t in templates if t.get("origin") == "global"]
                    print(f"   → Templates encontrados: {len(templates)}")
                    print(f"   → Templates GLOBAIS (global): {len(globals)}")
                else:
                    print(f"❌ FALHA: SuperAdmin recebeu {resp.status_code}: {resp.text}")

        # 5. Teste Segurança (User de Controle)
        if self.gym_id and self.token_control:
            print("🛡️ Testando segurança: Usuário comum tentando acessar gerenciamento...")
            async with httpx.AsyncClient() as client:
                headers = {"Authorization": f"Bearer {self.token_control}", "X-Gym-Id": self.gym_id}
                resp = await client.get(f"{API_URL}/management/workout-templates", headers=headers)
                
                if resp.status_code == 403:
                    print("✅ SEGURANÇA OK: Usuário comum recebeu 403 Forbidden.")
                else:
                    print(f"⚠️ VULNERABILIDADE: Usuário comum recebeu {resp.status_code} em endpoint restrito!")

        print("\n🏁 Testes finalizados.")

if __name__ == "__main__":
    qa = IronLogQA()
    asyncio.run(qa.run_test())
