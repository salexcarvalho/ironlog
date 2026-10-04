import asyncio
import httpx
import sys
import os

# Add api to path to use models/configs if needed, but we'll stick to requests
API_URL = "http://localhost:9500/api/v1"

async def test_superadmin_access():
    email = os.environ.get("SEED_DASHBOARD_ADMIN_EMAIL", "admin@ironlog.local")
    # Note: Password was 'password' or something similar in common local setups.
    # Looking at create_legacy scripts, often it's 'password'
    password = "password123" 
    
    print(f"🚀 Testing SuperAdmin access for {email}...")
    
    async with httpx.AsyncClient() as client:
        # 1. Login
        login_resp = await client.post(
            f"{API_URL}/auth/login",
            json={"email": email, "password": password}
        )
        
        if login_resp.status_code != 200:
            print(f"❌ Login failed ({login_resp.status_code}): {login_resp.text}")
            return

        tokens = login_resp.json()["tokens"]
        access_token = tokens["access_token"]
        headers = {"Authorization": f"Bearer {access_token}"}
        
        print("✅ Login successful")

        # 2. Get any Gym ID first (SuperAdmin should be able to list them)
        gyms_resp = await client.get(f"{API_URL}/gyms", headers=headers)
        if gyms_resp.status_code != 200:
            print(f"❌ Failed to list gyms ({gyms_resp.status_code}): {gyms_resp.text}")
            return
            
        gyms = gyms_resp.json()
        if not gyms:
            print("⚠️ No gyms found in DB. Cannot test tenant bypass fully without a gym context.")
            return
            
        gym_id = gyms[0]["id"]
        headers["X-Gym-Id"] = gym_id
        print(f"📍 Using Gym ID: {gym_id} ({gyms[0].get('name')})")

        # 3. Test Workout Templates endpoint (The one that was 403)
        # Endpoint: GET /management/workout-templates
        templates_resp = await client.get(
            f"{API_URL}/management/workout-templates",
            headers=headers
        )
        
        if templates_resp.status_code == 200:
            print("🔥 SUCCESS: SuperAdmin accessed management templates successfully!")
            templates = templates_resp.json()
            global_count = sum(1 for t in templates if t.get("user_id") is None)
            print(f"📊 Templates found: {len(templates)} ({global_count} globalized)")
        else:
            print(f"❌ Access failed ({templates_resp.status_code}): {templates_resp.text}")

if __name__ == "__main__":
    asyncio.run(test_superadmin_access())
