def test_users_says_hello(client):
    response = client.get("/users")
    assert response.status_code == 200
    assert response.json() == {"message": "Hola desde el modulo user"}
