import requests
import json

# Get the token first
login_response = requests.post('http://localhost:8000/api/v1/auth/login', 
    json={'email': 'test@test.com', 'password': 'password123'})
token = login_response.json()['access_token']
print('✓ Token obtained')

# Try to create a pie chart (using dataset ID 7 from your error)
headers = {'Authorization': f'Bearer {token}'}
response = requests.post('http://localhost:8000/api/v1/visualize/7/pie?x_column=Team1&y_column=Team2', 
    headers=headers)

print(f'Status Code: {response.status_code}')
if response.status_code == 201:
    data = response.json()
    print('✓ Pie chart created successfully!')
    print(f'Chart path: {data["file_path"]}')
elif response.status_code == 422:
    print('✗ 422 Error (Parameter mismatch)')
    print(json.dumps(response.json(), indent=2))
else:
    print(f'Response: {response.json()}')
