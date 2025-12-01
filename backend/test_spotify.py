import os
import requests
import base64
from dotenv import load_dotenv

# Load keys
load_dotenv()

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

print(f"🔹 ID: {CLIENT_ID[:5]}..." if CLIENT_ID else "❌ Missing Client ID")
print(f"🔹 Secret: {CLIENT_SECRET[:5]}..." if CLIENT_SECRET else "❌ Missing Secret")

def test_connection():
    # 1. Try to get Token
    auth_str = f"{CLIENT_ID}:{CLIENT_SECRET}"
    auth_b64 = base64.b64encode(auth_str.encode()).decode()
    
    print("\n1️⃣  Requesting Token...")
    token_res = requests.post(
        "https://accounts.spotify.com/api/token",
        headers={
            "Authorization": f"Basic {auth_b64}",
            "Content-Type": "application/x-www-form-urlencoded"
        },
        data={"grant_type": "client_credentials"}
    )
    
    if token_res.status_code != 200:
        print(f"❌ Auth Failed: {token_res.status_code}")
        print(token_res.text)
        return
        
    token = token_res.json()['access_token']
    print("✅ Token Received!")

    # 2. Try a Basic Search (Simpler than Recommendations)
    print("\n2️⃣  Testing Basic Search Endpoint...")
    search_res = requests.get(
        "https://api.spotify.com/v1/search",
        headers={"Authorization": f"Bearer {token}"},
        params={"q": "test", "type": "track", "limit": 1}
    )
    
    if search_res.status_code == 200:
        print("✅ Search Endpoint Works!")
    else:
        print(f"❌ Search Endpoint Failed: {search_res.status_code}")
        print(search_res.text)

    # 3. Try Recommendations (The one failing for you)
    print("\n3️⃣  Testing Recommendations Endpoint...")
    rec_url = "https://api.spotify.com/v1/recommendations"
    rec_res = requests.get(
        rec_url,
        headers={"Authorization": f"Bearer {token}"},
        params={
            "seed_genres": "pop",
            "limit": 1,
            "market": "US"
        }
    )
    
    print(f"URL Requested: {rec_res.url}")
    if rec_res.status_code == 200:
        print("✅ Recommendations Endpoint Works!")
        print(rec_res.json()['tracks'][0]['name'])
    else:
        print(f"❌ Recommendations Failed: {rec_res.status_code}")
        print(f"Response: '{rec_res.text}'")

if __name__ == "__main__":
    test_connection()