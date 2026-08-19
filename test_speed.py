import requests
import time

token = requests.post('http://127.0.0.1:8000/api/auth/login', json={'username':'analyst','password':'analyst123'}).json()['access_token']
headers = {'Authorization': f'Bearer {token}'}

# Create category
cat = requests.post('http://127.0.0.1:8000/api/categories', json={'name':'Bodywash','track_id':1}, headers=headers).json()
cat_id = cat['id']
print('Created Category ID:', cat_id)

# 1. Initial signals fetch
t0 = time.time()
sig = requests.get(f'http://127.0.0.1:8000/api/categories/{cat_id}/signals', headers=headers).json()
print(f"✓ Initial signals fetch: {time.time()-t0:.2f}s | Trends: {len(sig.get('trends', []))} points | Reddit: {len(sig.get('posts', []))} posts")

# 2. Add keyword
t1 = time.time()
add_res = requests.post(f'http://127.0.0.1:8000/api/categories/{cat_id}/add-trend-keyword?keyword=salicylic%20acid', headers=headers).json()
print(f"✓ Adding keyword 'salicylic acid': {time.time()-t1:.2f}s | Trends count: {len(add_res.get('trends', []))}")

# 3. Remove keyword
t2 = time.time()
rem_res = requests.post(f'http://127.0.0.1:8000/api/categories/{cat_id}/remove-trend-keyword?keyword=salicylic%20acid', headers=headers).json()
print(f"✓ Removing keyword 'salicylic acid': {time.time()-t2:.2f}s | Trends count: {len(rem_res.get('trends', []))}")

# Clean up test category
requests.delete(f'http://127.0.0.1:8000/api/categories/{cat_id}', headers=headers)
print("✓ Test category cleaned up.")
