import requests
import json

# Get the token first
login_response = requests.post('http://localhost:8000/api/v1/auth/login', 
    json={'email': 'test@test.com', 'password': 'password123'})
token = login_response.json()['access_token']
print('Token obtained')

# List datasets
headers = {'Authorization': f'Bearer {token}'}
response = requests.get('http://localhost:8000/api/v1/datasets', headers=headers)
datasets = response.json()
print(f'Datasets: {len(datasets)} found')
if datasets:
    print('\nAvailable datasets:')
    for ds in datasets[:5]:
        print(f'  - ID: {ds["id"]}, File: {ds["filename"]}')
        
    # Try pie chart with the first dataset
    dataset_id = datasets[0]['id']
    print(f'\nTesting pie chart with dataset {dataset_id}...')
    response = requests.post(
        f'http://localhost:8000/api/v1/visualize/{dataset_id}/pie?x_column=Team1&y_column=Team2', 
        headers=headers)
    
    print(f'Status Code: {response.status_code}')
    if response.status_code == 201:
        data = response.json()
        print('SUCCESS: Pie chart created!')
        print(f'Chart path: {data["file_path"]}')
    elif response.status_code == 400:
        print('ERROR: Column not found in dataset')
        print(json.dumps(response.json(), indent=2))
    elif response.status_code == 422:
        print('ERROR: 422 - Parameter mismatch')
        print(json.dumps(response.json(), indent=2))
    else:
        print(json.dumps(response.json(), indent=2))
else:
    print('No datasets found')
