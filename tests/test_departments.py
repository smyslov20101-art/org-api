"""
Тесты для API организационной структуры.
"""


def test_create_department(client):
    r = client.post("/departments/", json={"name": "Engineering"})
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "Engineering"
    assert data["parent_id"] is None
    assert "id" in data


def test_create_department_empty_name(client):
    r = client.post("/departments/", json={"name": "  "})
    assert r.status_code == 422


def test_create_child_department(client):
    parent = client.post("/departments/", json={"name": "Root"}).json()
    child = client.post("/departments/", json={"name": "Child", "parent_id": parent["id"]}).json()
    assert child["parent_id"] == parent["id"]


def test_duplicate_name_same_parent(client):
    parent = client.post("/departments/", json={"name": "Root"}).json()
    client.post("/departments/", json={"name": "Backend", "parent_id": parent["id"]})
    r = client.post("/departments/", json={"name": "Backend", "parent_id": parent["id"]})
    assert r.status_code == 409


def test_create_employee(client):
    dept = client.post("/departments/", json={"name": "HR"}).json()
    r = client.post(f"/departments/{dept['id']}/employees/", json={
        "full_name": "Иванов Иван",
        "position": "Разработчик",
        "hired_at": "2024-01-15",
    })
    assert r.status_code == 201
    assert r.json()["full_name"] == "Иванов Иван"


def test_create_employee_nonexistent_dept(client):
    r = client.post("/departments/9999/employees/", json={
        "full_name": "Тест",
        "position": "Тест",
    })
    assert r.status_code == 404


def test_get_department_with_tree(client):
    root = client.post("/departments/", json={"name": "Root"}).json()
    child = client.post("/departments/", json={"name": "Child", "parent_id": root["id"]}).json()
    client.post(f"/departments/{root['id']}/employees/", json={"full_name": "Сотрудник", "position": "Dev"})

    r = client.get(f"/departments/{root['id']}?depth=2")
    assert r.status_code == 200
    data = r.json()
    assert len(data["children"]) == 1
    assert data["children"][0]["id"] == child["id"]
    assert len(data["employees"]) == 1


def test_get_department_no_employees(client):
    dept = client.post("/departments/", json={"name": "Empty"}).json()
    client.post(f"/departments/{dept['id']}/employees/", json={"full_name": "Кто-то", "position": "Dev"})
    r = client.get(f"/departments/{dept['id']}?include_employees=false")
    assert r.json()["employees"] == []


def test_patch_department(client):
    dept = client.post("/departments/", json={"name": "OldName"}).json()
    r = client.patch(f"/departments/{dept['id']}", json={"name": "NewName"})
    assert r.status_code == 200
    assert r.json()["name"] == "NewName"


def test_patch_cycle_detection(client):
    parent = client.post("/departments/", json={"name": "Parent"}).json()
    child = client.post("/departments/", json={"name": "Child", "parent_id": parent["id"]}).json()
    # Пытаемся сделать parent дочерним к child — цикл
    r = client.patch(f"/departments/{parent['id']}", json={"parent_id": child["id"]})
    assert r.status_code == 409


def test_patch_self_parent(client):
    dept = client.post("/departments/", json={"name": "Self"}).json()
    r = client.patch(f"/departments/{dept['id']}", json={"parent_id": dept["id"]})
    assert r.status_code == 409


def test_delete_cascade(client):
    parent = client.post("/departments/", json={"name": "Parent"}).json()
    child = client.post("/departments/", json={"name": "Child", "parent_id": parent["id"]}).json()
    client.post(f"/departments/{child['id']}/employees/", json={"full_name": "Emp", "position": "Dev"})

    r = client.delete(f"/departments/{parent['id']}?mode=cascade")
    assert r.status_code == 204
    assert client.get(f"/departments/{child['id']}").status_code == 404


def test_delete_reassign(client):
    source = client.post("/departments/", json={"name": "Source"}).json()
    target = client.post("/departments/", json={"name": "Target"}).json()
    emp = client.post(f"/departments/{source['id']}/employees/", json={
        "full_name": "Сотрудник",
        "position": "Dev",
    }).json()

    r = client.delete(f"/departments/{source['id']}?mode=reassign&reassign_to_department_id={target['id']}")
    assert r.status_code == 204

    # Сотрудник должен быть в target
    target_data = client.get(f"/departments/{target['id']}").json()
    emp_ids = [e["id"] for e in target_data["employees"]]
    assert emp["id"] in emp_ids
